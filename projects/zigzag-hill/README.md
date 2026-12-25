# Zigzag Hill (B6 Meme Story Animation)

A 60-second 9:16 short made with the B6 Studio 62 engine. Bruno pushes a giant ball straight up a hill and loses. Ivy zigzags up the same hill. The film explains the inclined plane and ends on a snail.

| File | Purpose |
| --- | --- |
| `lines.json` | Narration lines, pause weights, Kokoro voice (`am_michael`) and target length |
| `tts.py` | Records each line with Kokoro TTS and lays the take out on a 60.0 s timeline. Writes `voice/` |
| `voice/` | The recorded take: `voice.wav`, Kokoro word timestamps, `timeline.json`, `story.txt` |
| `build.py` | B6 source: street set, both characters, rolling balls, chalk trails, screw cutaway, snail, 21 native 9:16 shots, captions and score. All timing is keyed to the recorded words |
| `calib.py` | Small calibration scene used to check the street geometry and camera angles |
| `ci.sh`, `ci.json` | CI pipeline. `ci.json` picks the stage: `calib`, `probe`, `preview` or `final` |
| `sheet.py` | Builds contact sheets from probe frames |

The workflow `.github/workflows/b6-zigzag-hill.yml` runs on `ubuntu-24.04`. It renders on Mesa's llvmpipe CPU Vulkan adapter, so no GPU is needed. Run 5 took about 7 minutes for the 540p preview and 38 minutes for the 1080x1920 render. Frames, contact sheets and the preview are pushed to the `b6-renders` branch. The final MP4 is a workflow artifact.

To re-record the voice, delete `voice/` and push. To change the picture, edit `build.py`. The next run re-times everything to the take in `voice/`.
