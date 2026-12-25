"""Short calibration scene: street geometry, facing direction, push pose, camera angles.
Usage: python calib.py PROJECT_DIR  (writes a minimal B6 Studio scaffold, silent mix)."""
import json
import math
import sys
import wave
from pathlib import Path

HERE = Path(__file__).resolve().parent
SKILL = HERE.parents[1] / "skills/directing-stickman-videos"
sys.path.insert(0, str(SKILL / "scripts/b6_author"))
from stage import Stage, ground, hold, ink, key, move, road  # noqa: E402

dst = Path(sys.argv[1])
dst.mkdir(parents=True)
(dst / "project.json").write_text(json.dumps({"style": "B6", "renderer": "b6-studio-62", "ratio": "9:16",
                                              "width": 1080, "height": 1920, "duration": 0, "scene": "shots.json"}))
(dst / "shots.json").write_text('{"tracks":{},"shots":[]}')
(dst / "captions.json").write_text("[]")


def mid(y):
    return 2.87 + 0.244 * math.sin(0.26 * y - 0.971) - 0.037 * (y - 14)


def P(x, y, h=0):
    return ground(mid(y) + x, y, h)


s = Stage("street", 10, primary="9:16")
R = 0.55
s.ball(P(-2.0, 10.0, R), R, "ff7a1f")
s.ball(P(-2.0, 10.0 - 0.0, R * 2 - 0.02), 0.06, ink)  # marker on top
s.actor("bruno", P(-2.0, 9.12, 0), "strain", side=1, lean=0.35, bend=0.12, stride=0.12,
        left=P(-2.06, 9.5, 0.75), right=P(-1.94, 9.5, 0.95))
s.actor("ivy", P(0.6, 9.6, 0), hold(0, "sly", 4, "grin"), side=-1)
s.ball(P(0.6, 10.6, 0.38), 0.38, "35c7e8")
for y in range(8, 21):
    s.ball(P(-3.2, y, 0.05), 0.05, "ffffff")       # white dots each metre along the left edge
s.ball(P(-2.0, 19.0, 0.25), 0.25, "ff2050")          # summit marker
s.ball(P(2.0, 19.0, 0.25), 0.25, "2050ff")
s.actor("fay", P(4.5, 11, 0.04), "smile", side=1)    # reference figure on the far sidewalk
s.shot(0, "Wide 3/4 up the street", P(-1, 13, 1.0), 6, 8, 0.7, 0.14)
s.shot(2, "Profile push, side=+1", P(-2, 9.6, 0.8), 3.2, 4.5, math.pi / 2, 0.08)
s.shot(4, "Bottom of street looking uphill", P(-0.5, 14, 1.2), 7, 10, 0.0, 0.1)
s.shot(6, "Top-down", P(0, 13, 0), 8, 9, 0.0, 1.25)
s.shot(8, "From summit looking down", P(-1, 12, 0.8), 6, 9, math.pi, 0.25)
s.write(dst)
sr = 48000
with wave.open(str(dst / "mix.wav"), "wb") as f:
    f.setparams((2, 2, sr, 0, "NONE", ""))
    f.writeframes(b"\0\0\0\0" * (sr * 10))
print("road(8..20)", [round(road(y), 3) for y in range(8, 21)])
