# Original fast electronic loop for the Kudos Wrapped presentations (video-game intro energy).
# Pure synthesis, no samples:  python3 tools/jingle.py out.wav   (then encode to MP3 with ffmpeg)
# 140 BPM in A minor, Am-F-C-G. 32 bars = 54.9 s and loops seamlessly:
#   bars 0-7 groove (kick, rolling bass, chip arp)  ->  8-15 drop with the lead hook
#   16-23 lift (half-time drums, hook answered, snare roll)  ->  24-31 big drop, hook doubled an octave up
import numpy as np, wave, sys

SR = 44100
BPM = 140
BEAT = 60 / BPM
SIX = BEAT / 4
BAR = 4 * BEAT
BARS = 32
N = int(round(BARS * BAR * SR))
rng = np.random.default_rng(140)

def ts(sec): return int(round(sec * SR))
def hz(n): return 440.0 * 2 ** ((n - 69) / 12)
def at16(bar, k): return bar * BAR + k * SIX

STEMS = {k: np.zeros((2, N)) for k in ("drums", "bass", "chords", "arp", "lead", "fx")}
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

def env(n, a=.003, d=.1, s=.6, r=.03):
    t = np.arange(n) / SR; e = np.where(t < a, t / a, s + (1 - s) * np.exp(-(t - a) / d))
    ri = min(n, ts(r)); e[n - ri:] *= np.linspace(1, 0, ri)
    return e

# band-limited oscillators (additive, so no aliasing)
def saw(f, n, phase=0.0):
    t = np.arange(n) / SR; K = max(1, min(40, int(16000 / f)))
    return sum(np.sin(2 * np.pi * k * f * t + k * phase) / k for k in range(1, K + 1)) * .6
def square(f, n, soft=0.0):
    t = np.arange(n) / SR; K = max(1, min(40, int(14000 / f)))
    return sum(np.sin(2 * np.pi * k * f * t) / k * (1 - soft * (k > 3)) for k in range(1, K + 1, 2)) * .8

# ---------------- drums ----------------
def kick(vel=1.0):
    n = ts(.28); t = np.arange(n) / SR
    f = 48 + 190 * np.exp(-t * 38)
    body = np.sin(2 * np.pi * np.cumsum(f) / SR) * np.exp(-t * 9)
    click = fft_filter(rng.standard_normal(n), lo=2500) * np.exp(-t * 500) * .35
    return np.tanh((body + click) * 1.8) * vel * .75

def clap(vel=1.0):
    n = ts(.25); t = np.arange(n) / SR
    noise = fft_filter(rng.standard_normal(n), lo=900, hi=6000)
    e = np.zeros(n)
    for off in (0, .009, .018):                       # three quick slaps, then the tail
        i = ts(off); e[i:] += np.exp(-(t[: n - i]) * 90)
    e += np.exp(-t * 16) * .5
    return noise * e * vel * .22

def hat(open_=False, vel=1.0):
    n = ts(.22 if open_ else .05); t = np.arange(n) / SR
    s = fft_filter(rng.standard_normal(n), lo=7500)
    return s * np.exp(-t * (14 if open_ else 80)) * vel * (.09 if open_ else .07)

def snare(vel=1.0):
    n = ts(.18); t = np.arange(n) / SR
    tone = np.sin(2 * np.pi * 190 * t) * np.exp(-t * 30) * .5
    noise = fft_filter(rng.standard_normal(n), lo=1500) * np.exp(-t * 22)
    return (tone + noise) * vel * .2

def crash(vel=1.0):
    n = ts(1.8); t = np.arange(n) / SR
    return fft_filter(rng.standard_normal(n), lo=5000) * np.exp(-t * 2.2) * vel * .1

def riser(dur):
    n = ts(dur); t = np.arange(n) / SR
    sweep = np.sin(2 * np.pi * np.cumsum(300 + 2600 * (t / dur) ** 2) / SR) * .25
    noise = fft_filter(rng.standard_normal(n), lo=3000) * .75
    return (sweep + noise) * (t / dur) ** 2.2 * .16

def downlifter():
    n = ts(1.2); t = np.arange(n) / SR
    return np.sin(2 * np.pi * np.cumsum(900 * np.exp(-t * 3) + 40) / SR) * np.exp(-t * 2.5) * .12

# ---------------- synths ----------------
def bass(note, dur, vel=1.0):
    n = ts(dur); f = hz(note)
    s = saw(f, n) * .7 + np.sin(2 * np.pi * f / 2 * np.arange(n) / SR) * .6   # saw + sub
    s = fft_filter(s, hi=1400)
    return np.tanh(s * 1.5) * env(n, .002, .08, .7, .015) * vel * .3

def stab(notes, dur, vel=1.0, bright=4500):
    """Supersaw chord: 3 detuned saws per note, stereo-spread."""
    n = ts(dur); L = np.zeros(n); R = np.zeros(n)
    for nt in notes:
        for j, det in enumerate((-.12, 0, .12)):
            v = saw(hz(nt) * 2 ** (det / 12), n, phase=rng.uniform(0, 6.28))
            if j == 0: L += v
            elif j == 2: R += v
            else: L += v * .7; R += v * .7
    e = env(n, .004, .18, .45, .04) * vel * .05
    return fft_filter(L, hi=bright) * e, fft_filter(R, hi=bright) * e

def chip(note, dur, vel=1.0):
    n = ts(dur)
    return square(hz(note), n, .3) * env(n, .001, .05, .35, .01) * vel * .1

def lead(note, dur, vel=1.0, glide_from=None):
    n = ts(dur); t = np.arange(n) / SR; f = hz(note)
    if glide_from is not None:
        f = f + (hz(glide_from) - f) * np.exp(-t / .03)
    vib = 1 + .006 * np.sin(2 * np.pi * 5.5 * t) * np.clip((t - .12) / .1, 0, 1)
    ph = 2 * np.pi * np.cumsum(f * vib) / SR
    s = sum(np.sin(k * ph) / k for k in range(1, 19)) * .5 + sum(np.sin(k * ph * 1.004) / k for k in range(1, 19, 2)) * .5
    s = fft_filter(s, hi=6500)
    return s * env(n, .004, .15, .75, .03) * vel * .085

# ---------------- music ----------------
PROG = [(57, [69, 72, 76]), (53, [69, 72, 77]), (48, [67, 72, 76]), (55, [67, 71, 74])]   # Am F C G
ARP = [0, 1, 2, 1, 0, 2, 1, 2]                                                            # chord-tone pattern
# lead hooks over 2 bars (16th index, midi, length in 16ths)
HOOK_A = [(0, 81, 2), (2, 84, 2), (4, 88, 3), (7, 86, 1), (8, 84, 2), (10, 81, 2), (12, 84, 4),
          (16, 81, 2), (18, 84, 2), (20, 88, 2), (22, 91, 2), (24, 89, 3), (27, 88, 1), (28, 86, 4)]
HOOK_B = [(0, 88, 3), (3, 86, 1), (4, 84, 2), (6, 81, 2), (8, 84, 3), (11, 86, 1), (12, 88, 4),
          (16, 89, 3), (19, 88, 1), (20, 86, 2), (22, 84, 2), (24, 83, 4), (28, 79, 2), (30, 83, 2)]

def part(b):
    return "groove" if b < 8 else "drop" if b < 16 else "lift" if b < 24 else "big"

def four_floor(b):
    return not (part(b) == "lift")

for b in range(BARS):
    pt = part(b)
    root, ch = PROG[b % 4]
    last = b % 8 == 7

    # ---- drums
    if pt == "lift":
        if b < 22:                                     # half-time: kick on 1 and the "and" of 3, clap on 3
            for k in (0, 10): place("drums", kick(.95), at16(b, k))
            place("drums", clap(1.0), at16(b, 8), pan=.05)
        else:                                          # snare roll into the big drop
            step = 2 if b == 22 else 1
            for k in range(0, 16, step):
                p = ((b - 22) * 16 + k) / 32
                place("drums", snare(.35 + .65 * p), at16(b, k))
            place("drums", kick(1.0), at16(b, 0))
    else:
        for k in range(4):
            if last and k == 3: continue
            place("drums", kick(1.0), b * BAR + k * BEAT)
        for k in (4, 12): place("drums", clap(1.0), at16(b, k), pan=.05)
        if last:
            for k in (12, 13, 14, 15): place("drums", snare(.5 + .15 * (k - 12)), at16(b, k))
    for k in range(16):
        if k % 4 == 2: place("drums", hat(True, .9 if pt != "groove" else .7), at16(b, k), pan=.3)
        elif pt in ("drop", "big") or k % 2 == 0:
            place("drums", hat(False, 1.0 if k % 2 == 0 else .6), at16(b, k), pan=-.3)
    if b in (7, 15, 31): place("fx", riser(BAR), b * BAR)
    if b == 22: place("fx", riser(2 * BAR), b * BAR)
    if b % 8 == 0:
        place("fx", crash(1.0 if pt in ("drop", "big") else .7), b * BAR, pan=-.25)
        if pt in ("drop", "big"): place("fx", downlifter(), b * BAR, pan=.2)

    # ---- bass: rolling off-beat octaves in the drops, driving off-beats elsewhere
    if pt in ("drop", "big"):
        for k in range(16):
            if k % 4 == 0: continue                    # leave room for the kick
            place("bass", bass(root - 12 + (12 if k % 2 else 0), SIX * .9, 1.0 if k % 4 == 2 else .8), at16(b, k))
    elif not (pt == "lift" and b >= 22):
        for k in range(2, 16, 4):
            place("bass", bass(root - 12, SIX * 1.8, .95), at16(b, k))
        if pt == "groove":
            for k in (7, 15): place("bass", bass(root, SIX * .9, .7), at16(b, k))

    # ---- supersaw chords: off-beat stabs in the drops, long pads in the lift, filtered stabs in the groove
    if pt in ("drop", "big"):
        for k in (2, 6, 10, 14):
            L, R = stab(ch, SIX * 1.6, 1.0, bright=5500 if pt == "big" else 4200)
            place("chords", L, at16(b, k), pan=-1); place("chords", R, at16(b, k), pan=1)
    elif pt == "lift":
        L, R = stab(ch, BAR * .98, .8, bright=1500 + 450 * (b - 16))       # filter opens bar by bar
        place("chords", L, at16(b, 0), pan=-1); place("chords", R, at16(b, 0), pan=1)
    else:
        for k in (2, 10):
            L, R = stab(ch, SIX * 1.2, .7, bright=1400 + 350 * b)
            place("chords", L, at16(b, k), pan=-1); place("chords", R, at16(b, k), pan=1)

    # ---- chip arpeggio, always on (the video-game sparkle)
    for k in range(16):
        nt = ch[ARP[k % 8]] + (12 if k >= 8 and pt != "groove" else 0)
        place("arp", chip(nt, SIX * .8, .8 if k % 2 else 1.0), at16(b, k), pan=.35 if k % 2 else -.35)

    # ---- lead hook
    if pt != "groove" and b % 2 == 0:
        hook = HOOK_B if (pt == "lift" or (pt == "big" and b % 4 == 2)) else HOOK_A
        prev = None
        for (k, nt, ln) in hook:
            if b == 22 and k >= 16: break              # leave the roll alone
            tb = b + k // 16
            place("lead", lead(nt, ln * SIX * .95, 1.0, glide_from=prev), at16(tb, k % 16))
            if pt == "big":
                place("lead", lead(nt - 12, ln * SIX * .95, .6), at16(tb, k % 16), pan=-.25)
                place("lead", lead(nt + 12, ln * SIX * .95, .3), at16(tb, k % 16), pan=.25)
            prev = nt

# ---------------- mix ----------------
t = np.arange(N) / SR
pos = (t % BEAT) / BEAT
side = np.zeros(N)                                      # sidechain only where the kick plays every beat
for b in range(BARS):
    if four_floor(b): side[ts(b * BAR):ts((b + 1) * BAR)] = 1
pump = 1 - .55 * np.exp(-pos * BEAT / .09) * side
gains = {"drums": 1.0, "bass": 1.0, "chords": 1.0, "arp": .8, "lead": 1.0, "fx": 1.0}
dry = sum(STEMS[k] * gains[k] * (pump if k in ("bass", "chords", "arp") else 1) for k in STEMS)

# ping-pong delay (dotted 8th) on lead and arp, wrapped so the loop is seamless
d = ts(BEAT * .75)
send = STEMS["lead"] * .5 + STEMS["arp"] * .3
echo = np.zeros_like(dry)
for rep in range(1, 5):
    sh = d * rep; g = .45 ** rep; src = send[(rep + 1) % 2]
    echo[rep % 2, sh:] += src[: N - sh] * g
    echo[rep % 2, :sh] += src[N - sh:] * g
# short plate, tail wrapped to the start
ir_n = ts(.9); ti = np.arange(ir_n) / SR
plate_in = STEMS["chords"] * .35 + STEMS["lead"] * .3 + STEMS["drums"] * .06
wet = np.zeros_like(dry)
for c in range(2):
    ir = fft_filter(rng.standard_normal(ir_n), lo=400, hi=8000) * np.exp(-ti * 6); ir[:ts(.01)] = 0
    L = N + ir_n
    full = np.fft.irfft(np.fft.rfft(plate_in[c], L) * np.fft.rfft(ir, L), L)
    wet[c] = full[:N]; wet[c, :ir_n] += full[N:N + ir_n]
mix = dry + echo * .35 + wet / np.max(np.abs(wet)) * np.max(np.abs(dry)) * .12
mix = np.tanh(mix / np.max(np.abs(mix)) * 1.8) / np.tanh(1.8)
mix /= np.max(np.abs(mix)) / .9
out = (mix.T * 32767).astype(np.int16)
with wave.open(sys.argv[1], "wb") as w:
    w.setnchannels(2); w.setsampwidth(2); w.setframerate(SR); w.writeframes(out.tobytes())
print(f"{N / SR:.1f}s written")
