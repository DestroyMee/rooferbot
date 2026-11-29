# Auswander-Check – Video-Vorlage

Erzeugt ein TikTok-Video (1080×1920) im Neon-Stil mit kostenloser Stimme (Piper „Thorsten“, CC0) und selbst erzeugter Musik.

## Neue Folge
1. `script.json` anpassen (Land, Folge, Kanalname, Sätze). Hervorgehobene Wörter: `{Anzeige|gesprochen|farbe}` (farbe: gold, red, green, white).
2. Zahlen und Szenen in `render.html` (Funktion `stage`) an das Land anpassen.
3. Bauen:
```
npm install
python3 tts.py voices/de_DE-thorsten-high.onnx   # Stimme + Timing (Emotional: voices/de_DE-thorsten_emotional-medium.onnx 4)
node render.js video                          # Animation
python3 music.py                              # Musik
ffmpeg -i build/video_silent.mp4 -i build/voice.wav -i build/music.wav -filter_complex "[2:a]volume=0.16[m];[1:a]aformat=channel_layouts=stereo,asplit[v][sc];[m][sc]sidechaincompress=threshold=0.05:ratio=4:attack=20:release=300[md];[v][md]amix=inputs=2:normalize=0,alimiter=limit=0.95[a]" -map 0:v -map "[a]" -c:v copy -c:a aac -b:a 192k -shortest auswander-check.mp4
```
Stimmen (CC0): https://github.com/k2-fsa/sherpa-onnx/releases/download/tts-models/vits-piper-de_DE-thorsten-high.tar.bz2 → .onnx + .onnx.json nach `voices/`
Vorschaubilder: `node render.js stills 5 20 40`
