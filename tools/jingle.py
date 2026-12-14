# Original upbeat dance-pop loop for the Kudos Wrapped presentations.
# Pure synthesis (no samples): python3 tools/jingle.py out.wav, then encode to MP3 with ffmpeg.
# 128 BPM, A minor (vi-IV-I-V), 32 bars ≈ 60 s, energetic all the way so it loops under any slide.
import numpy as np, wave, sys

SR = 44100
BPM = 128
BEAT = 60 / BPM
BAR = 4 * BEAT
BARS = 32
N = int(round(BARS * BAR * SR))
rng = np.random.default_rng(11)

def ts(sec): return int(round(sec * SR))
def hz(n): return 440.0 * 2 ** ((n - 69) / 12)

# stems, mixed at the end (pumped = ducked by the kick)
DRY = np.zeros((2, N)); PUMP = np.zeros((2, N))

def place(buf, sig, at, pan=0.0, gain=1.0):
    i = ts(at)
    if i >= N: return
    sig = sig[: N - i] * gain
    buf[0, i:i + len(sig)] += sig * np.cos((pan + 1) * np.pi / 4)
    buf[1, i:i + len(sig)] += sig * np.sin((pan + 1) * np.pi / 4)

def fft_filter(sig, lo=None, hi=None):
    S = np.fft.rfft(sig); f = np.fft.rfftfreq(len(sig), 1 / SR)
    m = np.ones_like(f)
    if lo: m *= 1 / (1 + (lo / np.maximum(f, 1)) ** 4)
    if hi: m *= 1 / (1 + (f / hi) ** 4)
    return np.fft.irfft(S * m, len(sig))

def adsr(n, a=.005, r=.05):
    e = np.ones(n); ai = min(n, max(1, ts(a))); ri = min(n, max(1, ts(r)))
    e[:ai] = np.linspace(0, 1, ai); e[n - ri:] *= np.linspace(1, 0, ri)
    return e

def saw(freq, n, harm_decay=0.0, maxh=40, detune_cents=0.0):
    """Band-limited saw by additive synthesis; harm_decay makes upper harmonics fade (pluck)."""
    t = np.arange(n) / SR
    f = freq * 2 ** (detune_cents / 1200)
    out = np.zeros(n); ph = rng.uniform(0, 2 * np.pi)
    H = int(min(maxh, 15000 / f))
    for k in range(1, H + 1):
        amp = 1 / k
        if harm_decay: amp = amp * np.exp(-t * harm_decay * k)
        out += amp * np.sin(2 * np.pi * f * k * t + ph * k)
    return out

# ---------------- instruments ----------------
_cache = {}
def supersaw_chord(notes, dur, vel=1.0):
    key = (tuple(notes), round(dur, 4))
    if key not in _cache:
        n = ts(dur)
        s = np.zeros(n)
        for nt in notes:
            for d in (-14, -7, 0, 7, 14):
                s += saw(hz(nt), n, maxh=24, detune_cents=d) * (1.0 if d == 0 else .6)
        _cache[key] = s * adsr(n, .01, .08) / (len(notes) * 4)
    return _cache[key] * vel * 0.55

def stab(notes, dur, vel=1.0):          # short bright chord hits on the off-beats
    n = ts(dur)
    s = sum(saw(hz(nt + 12), n, harm_decay=7, maxh=30) for nt in notes)
    return s * adsr(n, .002, .03) * np.exp(-np.arange(n) / SR * 6) * vel * 0.16

def lead(freq, dur, vel=1.0):           # plucky, bright, a touch of vibrato-free detune
    n = ts(dur + .12)
    s = saw(freq, n, harm_decay=3.2, maxh=36) + .5 * saw(freq * 2, n, harm_decay=6, maxh=18, detune_cents=6)
    e = np.exp(-np.arange(n) / SR * 2.2) * .75 + .25
    return s * e * adsr(n, .003, .1) * vel * 0.3

def bass(freq, dur, vel=1.0):
    n = ts(dur); t = np.arange(n) / SR
    s = np.sin(2 * np.pi * freq * t) * 1.0 + saw(freq, n, harm_decay=9, maxh=12) * .55
    return np.tanh(s * 1.6) * adsr(n, .003, .02) * vel * 0.42

def kick(vel=1.0):
    n = ts(.32); t = np.arange(n) / SR
    f = 46 + 150 * np.exp(-t * 38)
    body = np.sin(2 * np.pi * np.cumsum(f) / SR) * np.exp(-t * 7.5)
    click = rng.standard_normal(n) * np.exp(-t * 600) * .35
    return np.tanh((body + click) * 1.8) * vel * 0.95

_clap = None
def clap(vel=1.0):
    global _clap
    if _clap is None:
        n = ts(.28); t = np.arange(n) / SR
        nz = fft_filter(rng.standard_normal(n), lo=900, hi=7000)
        e = sum(np.exp(-np.maximum(t - d, 0) * 60) * (t >= d) for d in (0, .009, .018)) + np.exp(-np.maximum(t - .027, 0) * 14) * (t >= .027)
        _clap = nz * e / 3
    return _clap * vel * 0.33

_hats = {}
def hat(open_=False, vel=1.0):
    if open_ not in _hats:
        n = ts(.22 if open_ else .05); t = np.arange(n) / SR
        _hats[open_] = fft_filter(rng.standard_normal(n), lo=7000) * np.exp(-t * (13 if open_ else 80))
    return _hats[open_] * vel * (0.16 if open_ else 0.1)

def riser(dur):
    n = ts(dur); t = np.arange(n) / SR
    nz = rng.standard_normal(n)
    out = np.zeros(n); seg = ts(.05)
    for i in range(0, n, seg):           # sweep the noise brighter as it rises
        k = i / n
        chunk = nz[i:i + seg]
        out[i:i + len(chunk)] = fft_filter(np.pad(chunk, (0, seg - len(chunk))), lo=300 + 6000 * k, hi=1500 + 12000 * k)[:len(chunk)]
    return out * (t / dur) ** 2 * 0.22

def snare_roll(start, bars=1):
    steps = int(16 * bars)
    for k in range(steps):
        sub = 1 if k < steps / 2 else 2
        for j in range(sub):
            at = start + (k + j / sub) * BEAT / 4
            place(DRY, clap(.35 + .65 * k / steps), at, pan=.1)

# ---------------- arrangement ----------------
CH = {"Am": [57, 60, 64], "F": [53, 57, 60], "C": [52, 55, 60], "G": [55, 59, 62]}
ROOT = {"Am": 45, "F": 41, "C": 48, "G": 43}
PROG = ["Am", "F", "C", "G"]

# Original 2-bar hook, repeated with a variation (beat offset, midi, beats)
HOOK_A = [(0, 76, .5), (.5, 76, .5), (1, 72, .5), (1.5, 76, .5), (2.5, 79, .5), (3, 76, .5), (3.5, 74, .5),
          (4, 72, .5), (4.5, 72, .5), (5, 69, .5), (5.5, 72, .75), (6.5, 74, .5), (7, 72, .5), (7.5, 71, .5)]
HOOK_B = [(0, 76, .5), (.5, 76, .5), (1, 72, .5), (1.5, 76, .5), (2.5, 81, .5), (3, 79, .5), (3.5, 76, .5),
          (4, 74, .5), (4.5, 74, .5), (5, 76, .5), (5.5, 79, .75), (6.5, 76, .5), (7, 74, .5), (7.5, 71, .5)]

# sections: 0-7 groove, 8-15 drop, 16-23 groove (no hook in 16-19 -> breakdown-ish but driving), 24-31 drop
for b in range(BARS):
    t0 = b * BAR
    chn = PROG[b % 4]
    drop = 8 <= b < 16 or 24 <= b < 32
    groove = not drop
    pre = b in (7, 23)                       # bar before a drop: build

    # drums: four on the floor everywhere except the last half of a build bar
    for k in range(4):
        if pre and k >= 2: continue
        place(DRY, kick(1.0), t0 + k * BEAT)
    if not pre:
        for k in (1, 3): place(DRY, clap(1.0), t0 + k * BEAT, pan=.05)
    for k in range(4):
        place(DRY, hat(True, .9 if drop else .7), t0 + (k + .5) * BEAT, pan=.3)       # off-beat open hat
    for k in range(16 if drop else 8):
        step = BEAT / 4 if drop else BEAT / 2
        place(DRY, hat(False, .8 if k % 2 == 0 else .5), t0 + k * step, pan=-.3)
    if pre:
        snare_roll(t0 + 2 * BEAT, bars=.5)
        place(DRY, riser(BAR), t0)

    # bass: off-beat pumping eighths, octave pops in the drop
    for k in range(8):
        if k % 2 == 0 and not drop: continue
        note = ROOT[chn] + (12 if drop and k in (3, 7) else 0)
        place(PUMP, bass(hz(note), BEAT / 2 * .85), t0 + k * BEAT / 2)

    # chords
    if drop:
        place(PUMP, supersaw_chord(CH[chn], BAR), t0, gain=1.0)
    else:
        for k in (.5, 1.5, 2.5, 3.5):
            place(PUMP, stab(CH[chn], BEAT * .45), t0 + k * BEAT, pan=-.15 if k % 2 else .15)
        place(PUMP, supersaw_chord(CH[chn], BAR), t0, gain=.35)

    # hook: in the drops (bright, doubled) and in the second half of each groove section
    if (drop or b % 16 >= 4) and b % 2 == 0:
        hook = HOOK_B if (b // 2) % 2 else HOOK_A
        for (o, nt, ln) in hook:
            place(DRY, lead(hz(nt), ln * BEAT), t0 + o * BEAT, pan=.05, gain=1.0 if drop else .7)
            if drop: place(DRY, lead(hz(nt + 12), ln * BEAT, .35), t0 + o * BEAT + .006, pan=-.35)

# ---------------- mix ----------------
# sidechain: duck the pumped stems after every kick
t = np.arange(N) / SR
beat_pos = (t % BEAT) / BEAT
duck = 1 - .72 * np.exp(-beat_pos * BEAT / .085)
mix = DRY + PUMP * duck
# short stereo room
for d, g in ((.019, .14), (.031, .1)):
    k = ts(d)
    mix[0] += np.roll(mix[1], k) * g; mix[1] += np.roll(mix[0], k) * g
mix = np.tanh(mix * 1.15) / np.tanh(1.15)
mix /= np.max(np.abs(mix)) / 0.9
out = (mix.T * 32767).astype(np.int16)
with wave.open(sys.argv[1], "wb") as w:
    w.setnchannels(2); w.setsampwidth(2); w.setframerate(SR); w.writeframes(out.tobytes())
print(f"{N / SR:.1f}s written")
