# Original upbeat Christmas-pop loop for Advent of Kudos. Pure synthesis, no samples.
import numpy as np, wave, sys

SR = 44100
BPM = 124
BEAT = 60 / BPM
BAR = 4 * BEAT
BARS = 32                     # two 16-bar halves, the second busier
N = int(round(BARS * BAR * SR))
rng = np.random.default_rng(7)

def t_of(sec): return int(round(sec * SR))
def midi(n): return 440.0 * 2 ** ((n - 69) / 12)

L = np.zeros(N); R = np.zeros(N)

def place(sig, at, pan=0.0, gain=1.0):
    i = t_of(at)
    if i >= N: return
    sig = sig[: N - i] * gain
    l = np.cos((pan + 1) * np.pi / 4); r = np.sin((pan + 1) * np.pi / 4)
    L[i:i + len(sig)] += sig * l; R[i:i + len(sig)] += sig * r

def env(n, a=0.005, d=0.3, curve=6.0):
    t = np.arange(n) / SR
    e = np.exp(-t * curve / max(d, 1e-3))
    ai = max(1, t_of(a)); e[:ai] *= np.linspace(0, 1, ai)
    return e

# ---------------- instruments ----------------
def bell(freq, dur=1.4, vel=1.0):            # glockenspiel-ish: inharmonic partials
    n = t_of(dur); t = np.arange(n) / SR
    s = (np.sin(2*np.pi*freq*t) * np.exp(-t*3.2)
         + 0.45*np.sin(2*np.pi*freq*2.76*t) * np.exp(-t*7)
         + 0.25*np.sin(2*np.pi*freq*5.40*t) * np.exp(-t*12)
         + 0.12*np.sin(2*np.pi*freq*8.93*t) * np.exp(-t*20))
    s[:t_of(.002)] *= np.linspace(0, 1, t_of(.002))
    return s * vel * 0.46

def epiano(freqs, dur, vel=1.0):            # soft keys for chords
    n = t_of(dur + 0.25); t = np.arange(n) / SR
    s = np.zeros(n)
    for f in freqs:
        s += (np.sin(2*np.pi*f*t + 0.6*np.sin(2*np.pi*f*t)*np.exp(-t*5)) * np.exp(-t*2.2))
    rel = np.ones(n); k = t_of(dur)
    rel[k:] = np.linspace(1, 0, n - k)
    s *= rel; s[:t_of(.004)] *= np.linspace(0, 1, t_of(.004))
    return s * vel * 0.13

def bass(freq, dur, vel=1.0):               # round pluck
    n = t_of(dur); t = np.arange(n) / SR
    ph = 2*np.pi*freq*t
    s = np.sin(ph) + 0.35*np.sin(2*ph) + 0.12*np.sin(3*ph)
    e = np.exp(-t*4) * 0.8 + 0.2
    e[-t_of(.02):] *= np.linspace(1, 0, t_of(.02))
    return s * e * vel * 0.34

def kick(vel=1.0):
    n = t_of(.35); t = np.arange(n) / SR
    f = 48 + 110*np.exp(-t*30)
    s = np.sin(2*np.pi*np.cumsum(f)/SR) * np.exp(-t*9)
    return s * vel * 0.9

def clap(vel=1.0):
    n = t_of(.22); t = np.arange(n) / SR
    nz = rng.standard_normal(n)
    nz = np.convolve(nz, [1, -0.9], "same")            # brighten
    e = np.exp(-t*22) + 0.6*np.exp(-np.maximum(t-.012, 0)*30)*(t > .012)
    return np.convolve(nz * e, np.ones(4)/4, "same") * vel * 0.075

def hat(vel=1.0, open_=False):
    n = t_of(.18 if open_ else .05); t = np.arange(n) / SR
    nz = rng.standard_normal(n); nz = np.diff(np.concatenate([[0], nz]))
    return nz * np.exp(-t*(18 if open_ else 70)) * vel * 0.022

def sleigh(vel=1.0):                        # jingle: cluster of tiny metallic partials
    n = t_of(.16); t = np.arange(n) / SR
    s = np.zeros(n)
    for f in (5200, 6100, 7300, 8150, 9400):
        s += np.sin(2*np.pi*(f*(1+rng.uniform(-.01, .01)))*t + rng.uniform(0, 6))
    s *= rng.standard_normal(n)*0.4 + 0.6
    return s * np.exp(-t*30) * vel * 0.011

# ---------------- music ----------------
# Key of C. Progression per bar (I vi IV V | I iii IV V ... ) over 16 bars.
CH = {"C": [60, 64, 67], "Am": [57, 60, 64], "F": [53, 57, 60], "G": [55, 59, 62],
      "Em": [52, 55, 59], "Dm": [50, 53, 57], "G7": [55, 59, 62, 65]}
PROG = ["C", "Am", "F", "G", "C", "Em", "F", "G7",
        "Am", "F", "C", "G", "F", "G", "C", "G7"]

# Original melody: (beat offset within bar, midi note, length in beats); one list per bar.
MEL = [
    [(0, 76, 1), (1, 76, .5), (1.5, 79, .5), (2, 77, 1), (3, 76, 1)],
    [(0, 74, 1.5), (1.5, 72, .5), (2, 74, 2)],
    [(0, 72, 1), (1, 74, .5), (1.5, 76, .5), (2, 77, 1), (3, 81, 1)],
    [(0, 79, 3), (3, 74, .5), (3.5, 76, .5)],
    [(0, 79, 1), (1, 79, .5), (1.5, 81, .5), (2, 79, 1), (3, 76, 1)],
    [(0, 74, 1), (1, 76, 1), (2, 79, 2)],
    [(0, 81, 1), (1, 79, .5), (1.5, 77, .5), (2, 76, 1), (3, 74, 1)],
    [(0, 74, 2), (2, 79, .5), (2.5, 77, .5), (3, 74, 1)],
    [(0, 76, 1), (1, 72, .5), (1.5, 76, .5), (2, 81, 2)],
    [(0, 81, .5), (0.5, 79, .5), (1, 77, 1), (2, 72, 2)],
    [(0, 76, 1), (1, 79, 1), (2, 84, 1.5), (3.5, 83, .5)],
    [(0, 81, 1), (1, 79, 1), (2, 74, 2)],
    [(0, 77, 1), (1, 81, 1), (2, 84, 1), (3, 81, 1)],
    [(0, 83, 1), (1, 81, .5), (1.5, 79, .5), (2, 79, 2)],
    [(0, 84, 1), (1, 79, .5), (1.5, 76, .5), (2, 72, 1), (3, 76, 1)],
    [(0, 74, 2), (2, 79, .5), (2.5, 81, .5), (3, 83, 1)],
]

for b in range(BARS):
    bar0 = b * BAR
    half = b // 16                     # 0 = first pass, 1 = busier second pass
    i = b % 16
    ch = CH[PROG[i]]
    root = ch[0] - 24 if ch[0] - 24 >= 33 else ch[0] - 12

    # drums
    for k in range(4):
        place(kick(1.0 if k in (0, 2) else .85), bar0 + k*BEAT)
        if k in (1, 3): place(clap(), bar0 + k*BEAT, pan=.1)
    for k in range(8):
        place(hat(.9 if k % 2 else .55, open_=(k == 7 and i % 4 == 3)), bar0 + k*BEAT/2, pan=.35)
    for k in range(16 if half else 8):
        step = BEAT/4 if half else BEAT/2
        place(sleigh(1.0 if k % 2 == 0 else .6), bar0 + k*step, pan=-.4)

    # bass: driving eighths with an octave jump
    pat = [0, 0, 12, 0, 0, 0, 12, 7]
    for k, iv in enumerate(pat):
        place(bass(midi(root + iv), BEAT/2*.9, .9 if k % 2 == 0 else .7), bar0 + k*BEAT/2)

    # chords: off-beat stabs + a pad hit on 1
    freqs = [midi(n) for n in ch]
    place(epiano(freqs, BEAT*1.5, .8), bar0, pan=-.15)
    for k in (1.5, 2.5, 3.5):
        place(epiano([f*2 for f in freqs], BEAT*.35, .55), bar0 + k*BEAT, pan=.2)

    # melody (glockenspiel), doubled an octave up in the second pass
    for (o, note, ln) in MEL[i]:
        place(bell(midi(note), dur=max(.6, ln*BEAT+.5)), bar0 + o*BEAT, pan=.05)
        if half: place(bell(midi(note+12), dur=.7, vel=.35), bar0 + o*BEAT + .004, pan=-.25)
    # little sparkle run into every 4th bar
    if i % 4 == 3:
        for k, n in enumerate([84, 88, 91, 96]):
            place(bell(midi(n), .5, .35), bar0 + 3*BEAT + k*BEAT/4, pan=.5 - k*.3)

# ---------------- mix ----------------
# Wrap the tails that ran past the end back to the start, so the loop is seamless.
mix = np.stack([L, R])
# simple stereo room: short delays
for d, g in ((0.023, .18), (0.037, .14), (0.061, .1)):
    k = t_of(d)
    mix[0] += np.roll(mix[1], k) * g
    mix[1] += np.roll(mix[0], k) * g
mix = np.tanh(mix * 1.3) / np.tanh(1.3)
mix /= np.max(np.abs(mix)) / 0.89
out = (mix.T * 32767).astype(np.int16)
with wave.open(sys.argv[1], "wb") as w:
    w.setnchannels(2); w.setsampwidth(2); w.setframerate(SR); w.writeframes(out.tobytes())
print(f"{N/SR:.1f}s written")
