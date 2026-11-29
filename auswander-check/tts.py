"""Synthesize the voiceover with the free Piper voice and build a word timeline.

Usage: python3 tts.py <voice.onnx> [speaker_id]
Writes build/voice.wav and build/timeline.json
"""
import json, re, subprocess, sys, wave, os
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
BUILD = os.path.join(HERE, "build")
os.makedirs(BUILD, exist_ok=True)
MODEL = sys.argv[1]
SPEAKER = sys.argv[2] if len(sys.argv) > 2 else "0"
SR = json.load(open(MODEL + ".json"))["audio"]["sample_rate"]
GAP = 0.22          # pause between segments (s)
LENGTH_SCALE = "0.88"  # <1 = faster speech

TOKEN = re.compile(r"\{([^|}]*)\|([^|}]*)\|([^}]*)\}|(\S+)")


def parse(text):
    words = []
    for m in TOKEN.finditer(text):
        if m.group(4):
            words.append({"display": m.group(4), "spoken": m.group(4), "color": "white"})
        else:
            words.append({"display": m.group(1), "spoken": m.group(2), "color": m.group(3)})
    return words


def synth(text, path):
    subprocess.run(["python3", "-m", "piper", "-m", MODEL, "-f", path,
                    "--length-scale", LENGTH_SCALE, "-s", SPEAKER, "--sentence-silence", "0"],
                   input=text.encode(), check=True, capture_output=True)
    with wave.open(path) as w:
        return np.frombuffer(w.readframes(w.getnframes()), dtype=np.int16)


script = json.load(open(os.path.join(HERE, "script.json")))
audio, segs, t = [], [], 0.25
audio.append(np.zeros(int(0.25 * SR), np.int16))
for i, seg in enumerate(script["segments"]):
    words = parse(seg["text"])
    spoken = " ".join(w["spoken"] for w in words)
    pcm = synth(spoken, os.path.join(BUILD, f"seg{i:02d}.wav"))
    # trim silence
    env = np.abs(pcm.astype(np.float32))
    thr = env.max() * 0.04
    idx = np.where(env > thr)[0]
    pcm = pcm[max(idx[0] - 400, 0): idx[-1] + 800]
    dur = len(pcm) / SR
    # distribute word timings by spoken length (+ base weight)
    weights = np.array([len(w["spoken"]) + 3 for w in words], dtype=float)
    starts = np.concatenate([[0], np.cumsum(weights)[:-1]]) / weights.sum() * dur
    for w, s in zip(words, starts):
        w["t"] = round(t + s, 3)
        w.pop("spoken")
    segs.append({"scene": seg["scene"], "start": round(t, 3), "end": round(t + dur, 3), "words": words})
    audio.append(pcm)
    audio.append(np.zeros(int(GAP * SR), np.int16))
    t += dur + GAP

audio.append(np.zeros(int(1.6 * SR), np.int16))
full = np.concatenate(audio)
raw = os.path.join(BUILD, "voice_raw.wav")
with wave.open(raw, "wb") as w:
    w.setnchannels(1); w.setsampwidth(2); w.setframerate(SR); w.writeframes(full.tobytes())
# upsample + light polish (presence boost, compression, loudness)
subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", raw, "-af",
                "aresample=44100:resampler=soxr,highpass=f=70,equalizer=f=3500:t=q:w=1.2:g=3,"
                "acompressor=threshold=-18dB:ratio=3:attack=5:release=80,loudnorm=I=-15:TP=-1.5",
                "-ar", "44100", os.path.join(BUILD, "voice.wav")], check=True)
total = len(full) / SR
json.dump({**{k: script[k] for k in ("country", "episode", "channel", "handle")},
           "duration": round(total, 3), "segments": segs},
          open(os.path.join(BUILD, "timeline.json"), "w"), ensure_ascii=False, indent=1)
print(f"duration {total:.1f}s, {len(segs)} segments")
