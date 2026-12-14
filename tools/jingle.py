# Original upbeat funk/disco loop for the Kudos Wrapped presentations.
# Pure synthesis, no samples:  python3 tools/jingle.py out.wav   (then encode to MP3 with ffmpeg)
# 116 BPM in E minor. Verse vamp Em9-A13, chorus C-D-Bm-Em with a brass hook. 32 bars ≈ 66 s, loops.
# Plucked bass and guitar use Karplus-Strong string models; a convolution room ties the band together.
import numpy as np, wave, sys

SR = 44100
BPM = 116
BEAT = 60 / BPM
SIX = BEAT / 4                     # a 16th note
SWING = 0.10                       # delay of every other 16th, as a fraction of a 16th
BAR = 4 * BEAT
BARS = 32
N = int(round(BARS * BAR * SR))
rng = np.random.default_rng(23)

def ts(sec): return int(round(sec * SR))
def hz(n): return 440.0 * 2 ** ((n - 69) / 12)
def at16(bar, k):                  # time of 16th k in a bar, with swing
    return bar * BAR + k * SIX + (SWING * SIX if k % 2 else 0)

STEMS = {k: np.zeros((2, N)) for k in ("drums", "bass", "gtr", "keys", "brass", "lead")}
def place(stem, sig, t, pan=0.0, gain=1.0):
    i = ts(t)
    if i >= N or i < 0: return
    sig = sig[: N - i] * gain
    STEMS[stem][0, i:i + len(sig)] += sig * np.cos((pan + 1) * np.pi / 4)
    STEMS[stem][1, i:i + len(sig)] += sig * np.sin((pan + 1) * np.pi / 4)

def fft_filter(sig, lo=None, hi=None, order=2):
    S = np.fft.rfft(sig); f = np.fft.rfftfreq(len(sig), 1 / SR)
    m = np.ones_like(f)
    if lo: m *= 1 / np.sqrt(1 + (lo / np.maximum(f, 1)) ** (2 * order))
    if hi: m *= 1 / np.sqrt(1 + (f / hi) ** (2 * order))
    return np.fft.irfft(S * m, len(sig))

def fade(sig, a=.002, r=.02):
    n = len(sig); ai = min(n, max(1, ts(a))); ri = min(n, max(1, ts(r)))
    sig = sig.copy(); sig[:ai] *= np.linspace(0, 1, ai); sig[n - ri:] *= np.linspace(1, 0, ri)
    return sig

# ---------------- string model ----------------
def pluck(freq, dur, decay=.996, bright=.5, pick=None):
    """Karplus-Strong: a noise burst circulating in a damped delay line."""
    n = ts(dur); L = max(2, int(round(SR / freq)))
    burst = rng.uniform(-1, 1, L)
    if pick: burst = fft_filter(np.tile(burst, 4), hi=pick)[:L]          # softer pick = darker
    y = np.zeros(n + L + 1); y[1:L + 1] = burst
    a = bright
    for s in range(L + 1, n + L + 1, L):
        e = min(s + L, n + L + 1)
        y[s:e] = decay * (a * y[s - L:e - L] + (1 - a) * y[s - L - 1:e - L - 1])
    return y[1:n + 1]

# ---------------- instruments ----------------
def kick(vel=1.0):
    n = ts(.3); t = np.arange(n) / SR
    f = 50 + 120 * np.exp(-t * 32)
    body = np.sin(2 * np.pi * np.cumsum(f) / SR) * np.exp(-t * 8)
    click = fft_filter(rng.standard_normal(n), lo=2000) * np.exp(-t * 400) * .25
    return np.tanh((body + click) * 1.5) * vel * .85

def snare(vel=1.0):
    n = ts(.25); t = np.arange(n) / SR
    tone = np.sin(2 * np.pi * 185 * t) * np.exp(-t * 28) * .7 + np.sin(2 * np.pi * 330 * t) * np.exp(-t * 35) * .3
    nz = fft_filter(rng.standard_normal(n), lo=1500, hi=9000) * np.exp(-t * 16)
    return (tone * .6 + nz * .9) * vel * .42

_hat = {}
def hat(kind="c", vel=1.0):
    if kind not in _hat:
        n = ts({"c": .045, "o": .26, "tamb": .12}[kind]); t = np.arange(n) / SR
        nz = fft_filter(rng.standard_normal(n), lo=7500 if kind != "tamb" else 5000)
        if kind == "tamb":
            nz *= (np.sin(2 * np.pi * 26 * t) * .5 + .5)                 # jingles shaking
        _hat[kind] = nz * np.exp(-t * {"c": 90, "o": 11, "tamb": 22}[kind])
    return _hat[kind] * vel * {"c": .085, "o": .1, "tamb": .07}[kind]

def bass(note, dur, vel=1.0):
    s = pluck(hz(note), dur + .03, decay=.9985, bright=.62, pick=1400)
    s = fft_filter(s, hi=1800) * 1.6 + np.sin(2 * np.pi * hz(note) * np.arange(len(s)) / SR) * np.exp(-np.arange(len(s)) / SR * 3) * .35
    return fade(np.tanh(s * 1.4), .001, .025) * vel * .5

def chop(notes, vel=1.0):          # muted funk guitar 16th "chick"
    s = sum(pluck(hz(n), .09, decay=.97, bright=.5, pick=5000) for n in notes)
    return fade(fft_filter(s, lo=250), .001, .03) * vel * .16

def strum(notes, dur, vel=1.0):    # open strum, 8 ms between strings
    n = ts(dur); out = np.zeros(n + ts(.06))
    for j, nt in enumerate(notes):
        s = pluck(hz(nt), dur, decay=.9975, bright=.5, pick=6000)
        i = ts(.008 * j); out[i:i + len(s)] += s
    return fade(fft_filter(out, lo=180), .001, .05) * vel * .1

def keys(notes, dur, vel=1.0):     # electric-piano-ish bell tine + body
    n = ts(dur + .2); t = np.arange(n) / SR
    s = np.zeros(n)
    for nt in notes:
        f = hz(nt)
        s += np.sin(2 * np.pi * f * t + 1.2 * np.exp(-t * 6) * np.sin(2 * np.pi * f * 2 * t)) * np.exp(-t * 1.6)
        s += .2 * np.sin(2 * np.pi * f * 4.02 * t) * np.exp(-t * 9)
    return fade(s, .003, .2) * vel * .05

def brass(note, dur, vel=1.0, voices=(0, 12)):
    """Brass section stab: harmonics open up then settle, slight scoop into pitch."""
    n = ts(dur + .06); t = np.arange(n) / SR
    out = np.zeros(n)
    for v in voices:
        f0 = hz(note + v)
        scoop = 1 - .02 * np.exp(-t * 40)                                    # slides up into the note
        ph = 2 * np.pi * np.cumsum(f0 * scoop * (1 + .0025 * np.sin(2 * np.pi * 5.5 * t))) / SR
        bright = 4 + 10 * np.exp(-t * 9)                                     # brassy "blat" at the start
        for k in range(1, int(min(28, 12000 / f0)) + 1):
            out += np.sin(k * ph) / k * np.exp(-(k / bright) ** 2) * (1.0 if v == 0 else .6)
    env = np.minimum(1, t / .012) * (.75 + .25 * np.exp(-t * 6))
    return fade(np.tanh(out * env * 1.2), .005, .05) * vel * .2

def lead(note, dur, vel=1.0):      # bright synth lead doubling the hook an octave up
    n = ts(dur + .05); t = np.arange(n) / SR
    f = hz(note); ph = 2 * np.pi * f * t + .004 * np.sin(2 * np.pi * 6 * t) * 2 * np.pi * f / 6
    s = sum(np.sin(k * ph) / k * (.6 ** (k - 1)) for k in range(1, 7))
    return fade(s * np.exp(-t * 1.2), .004, .04) * vel * .1

def riser(dur):
    n = ts(dur); t = np.arange(n) / SR
    s = np.sin(2 * np.pi * np.cumsum(200 + 1800 * (t / dur) ** 2) / SR) * .3 + fft_filter(rng.standard_normal(n), lo=2500) * .7
    return s * (t / dur) ** 2.5 * .14

def crash(vel=1.0):
    n = ts(1.6); t = np.arange(n) / SR
    return fft_filter(rng.standard_normal(n), lo=4000) * np.exp(-t * 2.4) * vel * .11

# ---------------- harmony & hooks ----------------
# guitar voicings (midi), bass roots, keys voicings
VERSE = [("Em9", 40, [64, 67, 71, 74, 78]), ("A13", 45, [61, 66, 67, 73, 76])]
CHORUS = [("C", 36, [60, 64, 67, 71]), ("D", 38, [62, 66, 69, 72]), ("Bm", 47, [59, 62, 66, 69]), ("Em", 40, [59, 64, 67, 71])]
GTR = {"Em9": [64, 67, 71, 74], "A13": [61, 66, 67, 73], "C": [64, 67, 72], "D": [66, 69, 74], "Bm": [66, 71, 74], "Em": [64, 67, 71]}

# funk bass lines (16th index, interval from root, length in 16ths)
BASS_VERSE = [(0, 0, 2), (3, 12, 1), (4, 0, 1), (6, 10, 1), (7, 12, 1), (8, 0, 2), (10, 7, 1), (11, 10, 1), (12, 0, 1), (14, 12, 1), (15, 10, 1)]
BASS_CHORUS = [(0, 0, 1), (2, 12, 1), (4, 0, 1), (6, 12, 1), (8, 0, 1), (10, 12, 1), (12, 0, 1), (14, 12, 1)]
CHOP = [2, 3, 6, 10, 11, 14]                       # guitar chicks between the kicks

# brass hook for the chorus (16th index within a 2-bar phrase, midi, length in 16ths)
HOOK = [(0, 76, 2), (3, 79, 1), (4, 81, 2), (6, 79, 1), (8, 76, 3), (12, 74, 1), (13, 76, 3),
        (16, 78, 2), (19, 81, 1), (20, 83, 2), (22, 81, 1), (24, 79, 2), (26, 78, 2), (28, 76, 4)]
# verse brass punches answering the vamp (16th, midi)
PUNCH = [(6, 71), (7, 74), (14, 76)]

def section(b):
    p = b % 16
    return "chorus" if p >= 8 else "verse"

for b in range(BARS):
    sec = section(b)
    p = b % 16
    fill = p in (7, 15)                            # drum fill into the next section
    if sec == "verse":
        name, root, kv = VERSE[(b // 1) % 2]
    else:
        name, root, kv = CHORUS[(p - 8) % 4]

    # ---- drums: disco four-on-the-floor, swung 16th hats, open hat on the "and"
    for k in range(4):
        if fill and k == 3: continue
        place("drums", kick(1.0), b * BAR + k * BEAT)
        if k in (1, 3): place("drums", snare(1.0), at16(b, 4 * k), pan=.05)
    for k in range(16):
        if k % 4 == 2: place("drums", hat("o", .9), at16(b, k), pan=.25)
        else: place("drums", hat("c", 1.0 if k % 2 == 0 else .55), at16(b, k), pan=.25)
    if sec == "chorus":
        for k in range(0, 16, 2): place("drums", hat("tamb", .8 if k % 4 else 1), at16(b, k) + .004, pan=-.45)
    if fill:
        for k in (12, 13, 14, 15):
            place("drums", snare(.55 + .12 * (k - 12)), at16(b, k), pan=-.1 + .07 * (k - 12))
        place("drums", riser(BAR), b * BAR, pan=0)
    if p in (0, 8):
        place("drums", crash(1.0), b * BAR, pan=-.3)

    # ---- bass
    line = BASS_VERSE if sec == "verse" else BASS_CHORUS
    for (k, iv, ln) in line:
        place("bass", bass(root + iv, ln * SIX * .92, 1.0 if k % 4 == 0 else .8), at16(b, k))

    # ---- guitar: chicken-scratch in the verse, strums + chicks in the chorus
    g = GTR[name]
    for k in CHOP:
        place("gtr", chop(g, 1.0 if k in (2, 10) else .7), at16(b, k), pan=-.55)
    if sec == "chorus":
        for k in (0, 6, 8, 14):
            place("gtr", strum([n + 12 for n in g[:3]] if k % 8 else g, SIX * 2, .8), at16(b, k), pan=.55)

    # ---- keys: off-beat chords
    for k in ((4, 12) if sec == "verse" else (0, 4, 8, 12)):
        place("keys", keys(kv, SIX * 2.5, .9), at16(b, k + 2), pan=.2)

    # ---- brass
    if sec == "verse" and b % 2 == 1 and not fill:
        for (k, nt) in PUNCH:
            place("brass", brass(nt, SIX * 1.2, .8, voices=(0, -5)), at16(b, k), pan=.1)
    if sec == "chorus":
        phrase0 = b - (p - 8) % 2                    # start bar of the 2-bar phrase
        if (p - 8) % 2 == 0:
            for (k, nt, ln) in HOOK:
                tb = phrase0 + k // 16
                place("brass", brass(nt, ln * SIX * .95, 1.0, voices=(0, -12, -5)), at16(tb, k % 16), pan=0)
                if b >= 16: place("lead", lead(nt + 12, ln * SIX * .95), at16(tb, k % 16) + .003, pan=-.2)

# ---------------- mix ----------------
t = np.arange(N) / SR
pos = (t % BEAT) / BEAT
pump = 1 - .35 * np.exp(-pos * BEAT / .07)           # light kick sidechain on bass, keys and guitar
gains = {"drums": 1.0, "bass": 1.0, "gtr": 1.0, "keys": 1.0, "brass": 1.0, "lead": .8}
dry = sum(STEMS[k] * gains[k] * (pump if k in ("bass", "keys", "gtr") else 1) for k in STEMS)

# room: convolution with a short decaying stereo noise tail (bass and kick stay mostly dry)
ir_n = ts(1.1); ti = np.arange(ir_n) / SR
send = STEMS["brass"] * .5 + STEMS["keys"] * .45 + STEMS["gtr"] * .3 + STEMS["lead"] * .4 + STEMS["drums"] * .12
wet = np.zeros_like(dry)
for ch in range(2):
    ir = fft_filter(rng.standard_normal(ir_n), lo=300, hi=7000) * np.exp(-ti * 5.5); ir[:ts(.012)] = 0
    L = N + ir_n
    wet[ch] = np.fft.irfft(np.fft.rfft(send[ch], L) * np.fft.rfft(ir, L), L)[:N]
# the tail of the loop wraps to the start so it loops cleanly
mix = dry + wet / np.max(np.abs(wet)) * np.max(np.abs(dry)) * .18
mix = np.tanh(mix / np.max(np.abs(mix)) * 1.6) / np.tanh(1.6)
mix /= np.max(np.abs(mix)) / .9
out = (mix.T * 32767).astype(np.int16)
with wave.open(sys.argv[1], "wb") as w:
    w.setnchannels(2); w.setsampwidth(2); w.setframerate(SR); w.writeframes(out.tobytes())
print(f"{N / SR:.1f}s written")
