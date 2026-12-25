"""Record the narration with Kokoro TTS and lay it out on a fixed 60 s timeline.

Each script line is synthesized separately, trimmed to its spoken range, then
placed with weighted pauses so the film lands on lines.json "duration".
Writes voice.wav, words.json (real Kokoro word timestamps), timeline.json and story.txt.
"""
import json
import sys
import wave
from pathlib import Path

import numpy as np
from kokoro import KPipeline

SR = 24000
HERE = Path(__file__).resolve().parent
out = Path(sys.argv[1]) if len(sys.argv) > 1 else HERE / "voice"
out.mkdir(parents=True, exist_ok=True)
cfg = json.loads((HERE / "lines.json").read_text(encoding="utf-8"))
pipe = KPipeline(lang_code="a", repo_id="hexgrad/Kokoro-82M")
WEIGHT = {0: 0.0, 1: 1.0, 2: 1.6, 3: 2.4}


def synth(text, speed):
    audio, words, offset = [], [], 0.0
    for r in pipe(text, voice=cfg["voice"], speed=speed, split_pattern=None):
        a = r.audio.detach().cpu().numpy().astype(np.float32)
        for t in r.tokens:
            s, e = t.start_ts, t.end_ts
            if s is None or e is None:
                continue
            txt = t.text.strip()
            if not txt:
                continue
            if words and not any(ch.isalnum() for ch in txt):
                words[-1]["text"] += txt
                continue
            words.append({"text": txt, "start": offset + s, "end": offset + e})
        audio.append(a)
        offset += len(a) / SR
    a = np.concatenate(audio)
    a0 = max(0.0, words[0]["start"] - 0.04)
    a1 = min(len(a) / SR, words[-1]["end"] + 0.14)
    clip = a[int(a0 * SR): int(a1 * SR)].copy()
    fade = min(240, len(clip) // 4)
    clip[:fade] *= np.linspace(0, 1, fade)
    clip[-fade:] *= np.linspace(1, 0, fade)
    for w in words:
        w["start"] -= a0
        w["end"] -= a0
    return clip, words


def layout(speed):
    parts = [synth(l["text"], speed) for l in cfg["lines"]]
    speech = sum(len(c) / SR for c, _ in parts)
    weights = [WEIGHT[l["pause"]] for l in cfg["lines"]]
    free = cfg["duration"] - cfg["lead_in"] - cfg["tail"] - speech
    unit = free / sum(weights)
    return parts, speech, weights, unit


speed = cfg["speed"]
parts, speech, weights, unit = layout(speed)
while unit < 0.14 and speed < 1.3:
    speed = round(speed + 0.05, 2)
    print(f"Narration too long ({speech:.2f}s); retrying at speed {speed}", flush=True)
    parts, speech, weights, unit = layout(speed)
tail = cfg["tail"]
if unit > 0.62:
    tail += (unit - 0.62) * sum(weights)
    unit = 0.62
N = round(cfg["duration"] * SR)
track = np.zeros(N, np.float32)
t = cfg["lead_in"]
lines, allwords = [], []
for (clip, words), line, wgt in zip(parts, cfg["lines"], weights):
    a = round(t * SR)
    track[a: a + len(clip)] += clip[: N - a]
    ws = [{"text": w["text"], "start": round(t + w["start"], 3), "end": round(t + w["end"], 3)} for w in words]
    lines.append({"text": line["text"], "start": round(t, 3), "end": round(t + len(clip) / SR, 3), "words": ws})
    allwords += ws
    t += len(clip) / SR + unit * wgt
if t > cfg["duration"] - 0.6:
    raise SystemExit(f"Narration ends at {t:.2f}s, too close to the end")
peak = float(np.max(np.abs(track)))
track = track / peak * 0.89
with wave.open(str(out / "voice.wav"), "wb") as f:
    f.setparams((1, 2, SR, 0, "NONE", ""))
    f.writeframes((track * 32767).astype("<i2").tobytes())
(out / "words.json").write_text(json.dumps(allwords, indent=1), encoding="utf-8")
(out / "timeline.json").write_text(json.dumps({"duration": cfg["duration"], "voice": cfg["voice"], "speed": speed,
                                                "pause_unit": round(unit, 3), "speech": round(speech, 3),
                                                "lines": lines}, indent=1), encoding="utf-8")
(out / "story.txt").write_text(" ".join(l["text"] for l in cfg["lines"]) + "\n", encoding="utf-8")
print(json.dumps({"speed": speed, "speech_s": round(speech, 2), "pause_unit": round(unit, 3),
                  "last_word_end": allwords[-1]["end"], "words": len(allwords)}))
