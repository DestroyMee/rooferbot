"""Generate a royalty-free background bed (pad + soft beat + scene whooshes) with numpy.
Writes build/music.wav matching timeline duration."""
import json, os, wave
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
tl = json.load(open(os.path.join(HERE, "build", "timeline.json")))
SR = 44100
dur = tl["duration"]
n = int(dur * SR)
t = np.arange(n) / SR
rng = np.random.default_rng(3)

BPM = 96
beat = 60 / BPM
bar = beat * 4
# A minor - F - C - G (MIDI notes)
chords = [[57, 60, 64, 69], [53, 57, 60, 65], [48, 55, 60, 64], [55, 59, 62, 67]]
hz = lambda m: 440 * 2 ** ((m - 69) / 12)

pad = np.zeros(n)
for i in range(int(dur / bar) + 1):
    a, b = int(i * bar * SR), min(int((i + 1) * bar * SR + 0.3 * SR), n)
    if a >= n: break
    tt = np.arange(b - a) / SR
    env = np.minimum(1, tt / 0.6) * np.minimum(1, (b - a) / SR - tt) .clip(0, 1)
    seg = np.zeros(b - a)
    for m in chords[i % 4]:
        f = hz(m)
        for det in (-0.12, 0.12):
            ph = 2 * np.pi * f * (1 + det / 100) * tt
            seg += np.sin(ph) + 0.3 * np.sin(2 * ph) + 0.12 * np.sin(3 * ph)
    pad[a:b] += seg * env
pad *= 0.6 + 0.4 * np.sin(2 * np.pi * t / (beat * 2)) ** 2  # gentle pulse
pad /= np.abs(pad).max()

# soft kick + bass on every beat, hat on off-beats
drums = np.zeros(n)
k_len = int(0.35 * SR); kt = np.arange(k_len) / SR
kick = np.sin(2 * np.pi * (45 + 90 * np.exp(-kt * 30)) * kt) * np.exp(-kt * 9)
h_len = int(0.05 * SR)
hat = rng.standard_normal(h_len) * np.exp(-np.arange(h_len) / SR * 90)
hat = np.diff(hat, prepend=0)
start = 2.8  # beat starts with the title
for j in range(int((dur - start) / beat)):
    p = int((start + j * beat) * SR)
    if p + k_len < n: drums[p:p + k_len] += kick * 0.9
    q = int((start + (j + .5) * beat) * SR)
    if q + h_len < n: drums[q:q + h_len] += hat * 0.25

# whoosh at each scene change
fx = np.zeros(n)
w_len = int(0.45 * SR); wt = np.arange(w_len) / SR
noise = rng.standard_normal(w_len)
for s in tl["segments"][1:]:
    p = int((s["start"] - 0.25) * SR)
    if p < 0 or p + w_len >= n: continue
    env = np.sin(np.pi * wt / wt[-1]) ** 2
    # crude band sweep: mix of noise and its smoothed version
    sm = np.convolve(noise, np.ones(12) / 12, "same")
    fx[p:p + w_len] += (sm * (1 - wt / wt[-1]) + noise * 0.25 * wt / wt[-1]) * env * 0.5

mix = pad * 0.5 + drums * 0.55 + fx * 0.35
fade = np.minimum(1, t / 1.0) * np.minimum(1, (dur - t) / 1.5)
mix *= fade
mix = mix / np.abs(mix).max() * 0.9
st = np.stack([mix, mix], 1)
with wave.open(os.path.join(HERE, "build", "music.wav"), "wb") as w:
    w.setnchannels(2); w.setsampwidth(2); w.setframerate(SR)
    w.writeframes((st * 32767).astype(np.int16).tobytes())
print("music ok", round(dur, 1))
