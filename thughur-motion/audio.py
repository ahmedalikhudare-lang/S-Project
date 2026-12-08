"""Synthesizes the soundtrack (stadium beat + SFX) synced to the timeline in index.html.
usage: python3 audio.py out/sfx.wav"""
import sys, wave
import numpy as np

SR = 44100
DUR = 60.0
N = int(SR * DUR)
L = np.zeros(N); R = np.zeros(N)
rng = np.random.default_rng(5)
tt = np.arange(N) / SR


def add(sig, t, gain=1.0, pan=0.0):
    i = int(t * SR)
    if i >= N: return
    sig = sig[: N - i] * gain
    L[i:i + len(sig)] += sig * (1 - max(pan, 0))
    R[i:i + len(sig)] += sig * (1 + min(pan, 0))


def env(n, a=0.005, d=0.2):
    t = np.arange(n) / SR
    return np.minimum(t / a, 1) * np.exp(-t / d)


def lowpass(x, cut):
    a = np.exp(-2 * np.pi * cut / SR)
    y = np.empty_like(x); acc = 0.0
    for i, v in enumerate(x):
        acc = (1 - a) * v + a * acc; y[i] = acc
    return y


def kick():
    n = int(.45 * SR); t = np.arange(n) / SR
    return np.sin(2 * np.pi * np.cumsum(45 + 110 * np.exp(-t * 28)) / SR) * np.exp(-t * 7)


def tom(f=110):
    n = int(.5 * SR); t = np.arange(n) / SR
    return np.sin(2 * np.pi * np.cumsum(f * (1 + .5 * np.exp(-t * 20))) / SR) * np.exp(-t * 6) * .8


def clap():
    n = int(.2 * SR)
    return np.diff(rng.standard_normal(n + 1)) * env(n, .001, .05) * .5


def hat():
    n = int(.06 * SR)
    return np.diff(rng.standard_normal(n + 1)) * env(n, .001, .015) * .25


def whoosh(dur=.5):
    n = int(dur * SR); t = np.arange(n) / SR
    noise = rng.standard_normal(n)
    shape = np.sin(np.pi * (t / dur) ** .6) ** 2
    cut = 400 + 5000 * shape
    y = np.empty(n); acc = 0.0
    for i in range(n):
        a = np.exp(-2 * np.pi * cut[i] / SR); acc = (1 - a) * noise[i] + a * acc; y[i] = acc
    return y * shape * 1.6


def pop(f=900):
    n = int(.12 * SR); t = np.arange(n) / SR
    return np.sin(2 * np.pi * np.cumsum(f * (1 + 1.2 * np.exp(-t * 60))) / SR) * env(n, .001, .03)


def tap():
    n = int(.05 * SR)
    return (np.sin(2 * np.pi * 2200 * np.arange(n) / SR) * .5 + rng.standard_normal(n) * .3) * env(n, .0005, .008)


def key():
    n = int(.04 * SR)
    return (rng.standard_normal(n) * .5 + np.sin(2 * np.pi * 1500 * np.arange(n) / SR) * .3) * env(n, .0005, .006)


def bell(f, d=.6):
    n = int(d * 2 * SR); t = np.arange(n) / SR
    return (np.sin(2 * np.pi * f * t) + .4 * np.sin(2 * np.pi * f * 2.01 * t) + .15 * np.sin(2 * np.pi * f * 3.98 * t)) * env(n, .002, d * .45)


def impact():
    n = int(1.6 * SR); t = np.arange(n) / SR
    sub = np.sin(2 * np.pi * np.cumsum(36 + 60 * np.exp(-t * 9)) / SR) * np.exp(-t * 2.4)
    return sub + lowpass(rng.standard_normal(n), 900) * np.exp(-t * 6) * 1.5


def crowd(dur):
    n = int(dur * SR); t = np.arange(n) / SR
    x = lowpass(lowpass(rng.standard_normal(n), 1800), 2500)
    return x * np.sin(np.pi * t / dur) ** .7 * 3


midi = lambda m: 440 * 2 ** ((m - 69) / 12)
BPM = 110; beat = 60 / BPM
# epic minor bed: Dm Bb F C
chords = [[62, 65, 69], [58, 62, 65], [53, 57, 60], [60, 64, 67]]
pad = np.zeros(N)
for bar in range(int(DUR / (beat * 4)) + 1):
    i = int(bar * beat * 4 * SR); n = int(beat * 4 * SR)
    if i >= N: break
    ch = chords[bar % 4]; t = np.arange(n) / SR
    seg = sum(np.sin(2 * np.pi * midi(m + d) * t) * .05 for m in ch for d in (-.08, .08))
    seg = seg + np.sin(2 * np.pi * midi(ch[0] - 24) * t) * .35 * (1 - np.exp(-t * 30))
    seg = seg * np.minimum(t / .05, 1) * np.minimum((beat * 4 - t) / .05, 1)
    pad[i:i + n] += seg[: N - i]
pad = lowpass(pad, 1500)
bed = np.clip(tt / 2.0, 0, 1) * np.clip((DUR - tt) / 1.5, 0, 1)
L += pad * bed * .8; R += pad * bed * .8

for b in range(int(DUR / beat)):
    t = b * beat
    if 3.3 <= t < 58.5:
        add(kick(), t, .8)
        if b % 2: add(clap(), t, .5)
        add(hat(), t + beat / 2, .7, .3)
    if 0.5 <= t < 3.3 and b % 2 == 0:
        add(tom(90), t, .7)

# ---- SFX ----
for t in (.5, 7.0, 56.0):
    add(impact(), t, .85)
for t in (7.3, 16.3, 24.5, 34.3, 45.3, 52.4, 55.7, 28.3, 31.3, 39.0, 41.9):
    add(whoosh(.55), t, .5, rng.uniform(-.4, .4))
for t, a in [(1.3, .4), (1.6, .3), (2.3, .5), (2.6, .3), (3.3, .6), (4.0, .4)]:
    add(pop(700 + a * 600), t, a)
for t in (8.75, 11.7, 17.85, 20.6, 28.0, 35.9, 54.4, 55.2):
    add(tap(), t, .8)
for i in range(10): add(key(), 9.9 + i * .11, .5, .2)
for i in range(10): add(key(), 18.9 + i * .1, .5, .2)
for t in (12.55, 21.45):
    add(bell(midi(79)), t, .3); add(bell(midi(84)), t + .12, .3); add(bell(midi(91)), t + .24, .25)
for t in (9.15, 18.25, 38.2, 40.2):
    add(bell(midi(84), .3), t, .18)
for i in range(7): add(pop(800 + i * 60), 28.9 + i * .14, .35, (-.4, .4)[i % 2])
for i in range(6): add(pop(1000 + i * 50), 31.8 + i * .12, .25)
for t in (36.9, 37.4, 37.6, 37.9): add(pop(1200), t, .35)
for i in range(6): add(pop(700 + i * 80), 46.1 + i * .14, .35, (-.4, .4)[i % 2])
for i in range(6): add(pop(1300), 48.0 + i * .7, .2)
add(crowd(3.0), 39.2, .55)
add(bell(midi(84)), 39.4, .35); add(bell(midi(88)), 39.52, .35); add(bell(midi(91)), 39.64, .35); add(bell(midi(96)), 39.76, .3)

mx = max(np.abs(L).max(), np.abs(R).max())
fade = np.clip((DUR - tt) / .6, 0, 1)
data = (np.stack([L / mx * .89 * fade, R / mx * .89 * fade], 1) * 32767).astype('<i2')
with wave.open(sys.argv[1] if len(sys.argv) > 1 else 'out/sfx.wav', 'wb') as w:
    w.setnchannels(2); w.setsampwidth(2); w.setframerate(SR); w.writeframes(data.tobytes())
print('ok')
