"""Zigzag Hill: B6 Studio 62 source for a 60 s native 9:16 short.

Usage: python build.py PROJECT_DIR VOICE_DIR
PROJECT_DIR is a fresh `autopilot init --style B6 --ratio 9:16` scaffold.
VOICE_DIR holds the Kokoro take: voice.wav, words.json, timeline.json.
Every action is timed against the recorded words, so a new take re-times the film.
"""
import json
import math
import re
import sys
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
SKILL = HERE.parents[1] / "skills/directing-stickman-videos"
sys.path.insert(0, str(SKILL / "scripts/b6_author"))
from sound import Mix  # noqa: E402
from stage import Stage, cream, gold, hold, ink, key, lin, move, road, travel, white  # noqa: E402

project, voice_dir = Path(sys.argv[1]), Path(sys.argv[2])
TL = json.loads((voice_dir / "timeline.json").read_text(encoding="utf-8"))
DUR = TL["duration"]
LINES = TL["lines"]
FPS = 30


# ---------------------------------------------------------------- timing helpers
def ls(i):
    return LINES[i]["start"]


def le(i):
    return LINES[i]["end"]


def norm(s):
    return re.sub(r"[^a-z0-9]", "", s.lower())


def script_words():
    """Map each script word to Kokoro token times (tokens may split or merge words)."""
    out = []
    for li, line in enumerate(LINES):
        toks = [dict(w) for w in line["words"]]
        words = line["text"].split()
        j = 0
        for k, w in enumerate(words):
            target, got, start, end = norm(w), "", None, None
            while j < len(toks) and len(got) < len(target):
                got += norm(toks[j]["text"])
                start = toks[j]["start"] if start is None else start
                end = toks[j]["end"]
                j += 1
            if got != target or start is None:  # fall back to proportional timing inside the line
                a, b = line["start"], line["end"]
                start = a + (b - a) * k / len(words)
                end = a + (b - a) * (k + 1) / len(words)
            out.append({"text": w, "start": round(start, 3), "end": round(max(end, start + 0.04), 3), "line": li, "k": k})
    for a, b in zip(out, out[1:]):  # enforce monotonic order
        if b["start"] < a["start"]:
            b["start"] = a["start"]
        if b["end"] < b["start"]:
            b["end"] = b["start"]
    return out


WORDS = script_words()


def w(i, k):
    return next(x for x in WORDS if x["line"] == i and x["k"] == k)["start"]


def we(i, k):
    return next(x for x in WORDS if x["line"] == i and x["k"] == k)["end"]


def snap(t):
    return round(t * FPS) / FPS


# ---------------------------------------------------------------- street geometry
def mid(y):
    return 2.87 + 0.244 * math.sin(0.26 * y - 0.971) - 0.037 * (y - 14)


def P(x, y, h=0.0):
    """Road-relative point: x across the street from its centre line, y uphill, h above the surface."""
    return [round(mid(y) + x, 4), round(y, 4), round(road(y) + h, 4)]


def smooth(a, b, r):
    r = max(0.0, min(1.0, r))
    return a + (b - a) * r * r * (3 - 2 * r)


class Path2:
    """Piecewise path in road coordinates (x, y) with smoothstep easing between keys."""

    def __init__(self, *keys):
        self.k = sorted(keys)

    def __call__(self, t):
        k = self.k
        if t <= k[0][0]:
            return k[0][1], k[0][2]
        for (t0, x0, y0), (t1, x1, y1) in zip(k, k[1:]):
            if t < t1:
                r = (t - t0) / (t1 - t0)
                return smooth(x0, x1, r), smooth(y0, y1, r)
        return k[-1][1], k[-1][2]


STEP = 1 / 15
TS = [round(i * STEP, 4) for i in range(int(DUR / STEP) + 1)]


def compress(pairs, tol=1e-4):
    """Drop samples that lie on a constant run, keep run ends. pairs: [(t, value)]."""
    out = []
    for i, (t, v) in enumerate(pairs):
        if 0 < i < len(pairs) - 1:
            a, b = pairs[i - 1][1], pairs[i + 1][1]
            same = (lambda p, q: max(abs(m - n) for m, n in zip(p, q)) < tol) if isinstance(v, list) else (lambda p, q: abs(p - q) < tol)
            if same(a, v) and same(v, b):
                continue
        out.append((t, v))
    if len(out) == 1:
        out.append((DUR, out[0][1]))
    return lin(*[x for t, v in out for x in (t, v)])


def sample(f):
    return compress([(t, f(t)) for t in TS])


# ---------------------------------------------------------------- performance plan
S = Stage("street", DUR, primary="9:16")
LANE_B = -2.1      # Bruno's straight lane, across-street offset
RB, RI = 0.5, 0.4  # ball radii
Y0, YTOP = 9.4, 19.2

# Bruno's ball. Straight up, rolls back, straight again, then zigzag to the summit.
t_push = ls(2) + 0.15
t_half = we(3, 1)                       # "Halfway up..."
t_roll = w(3, 3) - 0.1                  # "rolled"
t_bottom = t_roll + 1.45
bruno_ball = Path2(
    (0, LANE_B, Y0 + 0.55),
    (t_push, LANE_B, Y0 + 0.55),
    (t_push + 1.2, LANE_B, Y0 + 1.25),
    (t_push + 1.6, LANE_B, Y0 + 1.15),   # slips back a little
    (t_push + 2.7, LANE_B, Y0 + 2.2),
    (t_push + 3.0, LANE_B, Y0 + 2.1),
    (t_half, LANE_B, Y0 + 3.4),          # halfway
    (t_roll, LANE_B, Y0 + 3.45),
    (t_bottom, LANE_B, Y0 - 0.2),        # rolls back to the bottom
    (t_bottom + 0.35, LANE_B, Y0 + 0.05),
    (ls(11) + 0.1, LANE_B, Y0 + 0.05),
    (ls(11) + 1.3, LANE_B, Y0 + 0.75),   # straight attempt number eight
    (ls(11) + 1.7, LANE_B, Y0 + 0.6),
    (le(11), LANE_B, Y0 + 1.5),
    (le(11) + 0.4, LANE_B, Y0 + 1.35),
    (w(12, 9) + 0.2, LANE_B, Y0 + 1.35),  # "gentler": the idea lands
)
# Bruno copies the zigzag after the explanation
bz_start, bz_end = w(12, 9) + 0.5, w(17, 1) - 0.25   # arrives on "eventually"
bz_x = [LANE_B, 1.6, -2.4, 1.2, -0.2]
bz_y = [Y0 + 1.35, Y0 + 3.4, Y0 + 5.6, Y0 + 7.8, YTOP + 0.15]
bz_keys = []
for i, (x, y) in enumerate(zip(bz_x, bz_y)):
    bz_keys.append((bz_start + (bz_end - bz_start) * i / (len(bz_x) - 1), x, y))
bruno_ball.k += bz_keys[1:]
bruno_ball.k.sort()

# Ivy's ball. Waits at the bottom, then six shallow legs across the road.
IVY_BALL0 = (-0.2, Y0 + 0.2)
legs_x = [3.0, -0.7, 3.0, -0.7, 3.0, 0.9]
legs_y = [IVY_BALL0[1] + 1.65 * (i + 1) for i in range(6)]
legs_y[-1] = YTOP
t_leg0 = w(7, 1)                     # "pushed sideways"
t_turn1 = w(7, 3)                    # "turned"
t_arrive = ls(16) + 0.35             # "Ivy reached the top first."
turns = [t_turn1] + [t_turn1 + (t_arrive - t_turn1) * i / 5 for i in range(1, 6)]
ivy_keys = [(0, *IVY_BALL0), (t_leg0, *IVY_BALL0)]
prev_t = t_leg0
for i, (tx, x, y) in enumerate(zip(turns, legs_x, legs_y)):
    ivy_keys.append((tx, x, y))
    if i < 5:
        ivy_keys.append((tx + 0.3, x, y))  # a short beat at each turn
ivy_ball = Path2(*ivy_keys)


def matmul(A, B):
    return [[sum(A[i][k] * B[k][j] for k in range(3)) for j in range(3)] for i in range(3)]


def rotation(axis, ang):
    x, y, z = axis
    c, s_, C = math.cos(ang), math.sin(ang), 1 - math.cos(ang)
    return [[c + x * x * C, x * y * C - z * s_, x * z * C + y * s_],
            [y * x * C + z * s_, c + y * y * C, y * z * C - x * s_],
            [z * x * C - y * s_, z * y * C + x * s_, c + z * z * C]]


def ball_track(name, path, r, color, spot, appear=None):
    """Rolling ball: centre track plus surface spots rotated by the distance travelled."""
    c = S.track(name, sample(lambda t: P(*path(t), r)))
    vis = {} if appear is None else {"from": appear}
    S.ball(c, r, color, **vis)
    pts = []
    for a in range(3):
        for b in range(4):
            th = math.pi * (a + 0.5) / 3
            ph = 2 * math.pi * (b + 0.5 * a) / 4
            pts.append([math.sin(th) * math.cos(ph), math.sin(th) * math.sin(ph), math.cos(th)])
    rot = [[1, 0, 0], [0, 1, 0], [0, 0, 1]]
    offs = {i: [] for i in range(len(pts))}
    last = None
    for t in TS:
        q = P(*path(t), r)
        if last is not None:
            dx, dy = q[0] - last[0], q[1] - last[1]
            dist = math.hypot(dx, dy)
            if dist > 1e-6:
                rot = matmul(rotation((-dy / dist, dx / dist, 0.0), dist / r), rot)
        last = q
        for i, p in enumerate(pts):
            offs[i].append((t, [round(sum(rot[j][k] * p[k] for k in range(3)) * r * 0.93, 4) for j in range(3)]))
    for i in offs:
        S.ball({"base": c, "offset": S.track(f"{name}_spot{i}", compress(offs[i]))}, [r * 0.2] * 3, spot, **vis)
    return c


n0 = len(S.items)
bball = ball_track("bball", bruno_ball, RB, "ff7a1f", "c83a12")
BRUNO_OBJS = S.items[n0:]
iball = ball_track("iball", ivy_ball, RI, "2fc4e0", "f5f0d8", appear=ls(5) - 0.4)


# ---------------------------------------------------------------- people
def direction(path, t, dt=0.15):
    x0, y0 = path(t - dt)
    x1, y1 = path(t + dt)
    dx, dy = x1 - x0, y1 - y0
    n = math.hypot(dx, dy)
    return (dx / n, dy / n, n / (2 * dt)) if n > 1e-4 else None


def pusher(name, path, r, gap, rest, hands_h, side_fn, init_dir, raise_right=None, lock=None):
    """Body follows behind its ball along the direction of travel. rest(t) -> (x, y) when not pushing.
    Hands sit on the ball while pushing and hang naturally otherwise. Lean follows the facing side."""
    state = {"dir": init_dir, "phi": 0.0, "last": None}
    feet, left, right, stride, phase, lean = [], [], [], [], [], []
    for t in TS:
        rx = rest(t)
        d = direction(path, t)
        if lock and lock(t):
            state["dir"] = lock(t)
        elif d and d[2] > 0.05:
            state["dir"] = d[:2]
        dx, dy = state["dir"]
        bx, by = path(t)
        fx, fy = (bx - dx * (r + gap), by - dy * (r + gap)) if rx is None else rx
        f = P(fx, fy, 0.004)
        step = 0.0 if state["last"] is None else math.dist(f[:2], state["last"][:2])
        state["phi"] += step / 0.34 * math.pi
        state["last"] = f
        moving = step > 0.004
        sd = side_fn(t)
        feet.append((t, f))
        stride.append((t, round(0.035 + (0.1 * math.sin(state["phi"]) if moving else 0.0), 4)))
        phase.append((t, round(0.85 * math.cos(state["phi"]) if moving else 0.0, 4)))
        on = rx is None
        if on:
            c = P(bx, by, r)
            tx, ty, tz = c[0] - dx * r * 0.88, c[1] - dy * r * 0.88, c[2]
            L = [tx - 0.07 * dy, ty + 0.07 * dx, tz + hands_h[0]]
            R = [tx + 0.07 * dy, ty - 0.07 * dx, tz + hands_h[1]]
        else:
            L = [f[0] - 0.3 * sd, f[1] - 0.05, f[2] + 0.62]
            R = [f[0] + 0.3 * sd, f[1] - 0.05, f[2] + 0.62]
            if raise_right and raise_right(t):
                R = [f[0] + 0.5 * sd, f[1] + 0.25, f[2] + 1.3]
        left.append((t, [round(v, 4) for v in L]))
        right.append((t, [round(v, 4) for v in R]))
        lean.append((t, round(sd * (0.3 if on and moving else 0.16 if on else 0.0), 3)))
    return dict(feet=S.track(name + "_feet", compress(feet)), left=compress(left), right=compress(right),
                stride=compress(stride), phase=compress(phase), lean=compress(lean))


def side_from(path, default=1):
    def f(t):
        d = direction(path, t)
        if d is None or d[2] < 0.05:
            return None
        return 1 if (d[0] > 0.2 or (abs(d[0]) <= 0.2 and d[1] > 0)) else -1
    vals, last = [], default
    for t in TS:
        v = f(t)
        last = last if v is None else v
        vals.append(last)
    return lambda t: vals[min(len(vals) - 1, max(0, round(t / STEP)))]


def side_track(fn):
    keys, last = [], None
    for t in TS:
        v = fn(t)
        if v != last:
            keys += [t, v]
            last = v
    return hold(*keys) if len(keys) > 2 else keys[1]


# Bruno's off-ball moments: chasing the ball down, slumped at the bottom, laughing.
def bruno_rest(t):
    if t_roll + 0.1 <= t < t_bottom + 0.6:
        x, y = bruno_ball(t)
        return LANE_B - 0.55, y - 0.9 + 0.4 * min(1, (t - t_roll) / 1.4)
    if t_bottom + 0.6 <= t < ls(11):
        return LANE_B - 0.55, Y0 - 0.85
    if w(12, 9) + 0.2 <= t < bz_start + 0.05:
        return None
    if t >= bz_end + 0.15:
        return -0.9, YTOP - 0.65
    return None


_bs = side_from(bruno_ball)
bruno_side = lambda t: (-1 if t_roll + 0.1 <= t < t_bottom + 0.6 else 1) if t < bz_start else _bs(t)  # noqa: E731
bruno = pusher("bruno", bruno_ball, RB, 0.42, bruno_rest, (-0.1, 0.12), bruno_side, (0.0, 1.0),
               raise_right=lambda t: ls(8) <= t < le(8) + 0.2,
               lock=lambda t: (0.0, 1.0) if t < bz_start else None)


def ivy_rest(t):
    if t < ls(5):
        return 2.8, Y0 - 0.6
    if t < w(6, 0):     # walks in from the bottom of the street
        r = (t - ls(5)) / (w(6, 0) - ls(5))
        return smooth(2.8, -0.75, r), smooth(Y0 - 0.6, IVY_BALL0[1] - 0.5, r)
    if t < t_leg0 - 0.3:
        return -0.75, IVY_BALL0[1] - 0.5
    if t >= t_arrive + 0.25:
        return 1.65, YTOP - 0.25
    return None


ivy_ball_side = side_from(ivy_ball)


def ivy_side(t):
    if ls(5) - 0.5 <= t < w(6, 0):
        return -1          # walking in, toward the bottom of the hill
    if t < t_leg0 - 0.3:
        return 1
    return ivy_ball_side(t)


ivy = pusher("ivy", ivy_ball, RI, 0.34, ivy_rest, (0.02, 0.02), ivy_side, (0.889, 0.458))
ivy_face = hold(0, "smile", ls(5), "sly", w(5, 4), "grin", ls(6), "sly", w(7, 3), "smile", ls(8), "wink",
                ls(9), "smile", ls(10), "grin", ls(13), "smile", ls(16), "proud", ls(18), "smile",
                w(18, 8), "gasp", ls(19), "doubt", w(19, 5), "wink")
bruno_face = hold(0, "proud", ls(1), "grin", t_push, "strain", w(2, 3), "teeth", w(2, 4), "strain",
                  t_half, "doubt", t_roll, "gasp", t_bottom + 0.5, "flat", ls(5), "doubt",
                  ls(8), "laugh", ls(9), "doubt", w(10, 3), "gasp", ls(11), "strain", w(12, 9), "idea",
                  bz_start, "strain", bz_end, "flat", w(18, 8), "gasp", ls(19), "caught")


# Ivy's apple rides in her free hand. While pushing, it is held near her chin.
def ivy_foot(t):
    r = ivy_rest(t)
    if r:
        return r
    bx, by = ivy_ball(t)
    d = direction(ivy_ball, t)
    dx, dy = d[:2] if d and d[2] > 0.05 else (0.889, 0.458)
    return bx - dx * (RI + 0.34), by - dy * (RI + 0.34)


def apple_at(t):
    f = P(*ivy_foot(t))
    bite = abs(t - w(5, 6)) < 0.25 or abs(t - ls(13)) < 0.25
    sd = ivy_side(t)
    return [round(f[0] - 0.16 * sd, 4), round(f[1] - 0.12, 4), round(f[2] + 1.12 + (0.1 if bite else 0), 4)]


apple_hand = S.track("apple", sample(apple_at))
IVY_IN = {"from": ls(5) - 0.4}
S.ball(apple_hand, [0.085, 0.08, 0.085], "e8292f", **IVY_IN)
S.stroke(move(apple_hand, 0, 0, 0.07), move(apple_hand, 0.02, 0, 0.12), 0.01, "5a3a22", **IVY_IN)
S.ball(move(apple_hand, 0.045, 0, 0.11), [0.035, 0.012, 0.02], "4fc24a", **IVY_IN)

BRUNO_OBJS.append(S.actor("bruno", bruno["feet"], S.track("bruno_face", bruno_face), size=1.0, lean=S.track("bruno_lean", bruno["lean"]), bend=key(0, 0.02, t_bottom + 0.4, 0.02, t_bottom + 0.8, 0.32, ls(8), 0.32, ls(8) + 0.4, 0.12, ls(11), 0.04),
        stride=S.track("bruno_stride", bruno["stride"]), phase=S.track("bruno_phase", bruno["phase"]), side=side_track(bruno_side),
        left=S.track("bruno_left", bruno["left"]), right=S.track("bruno_right", bruno["right"]),
        look=S.track("bruno_look", sample(lambda t: 0.4 * bruno_side(t))),
        gaze=key(0, 0.1, ls(1), 0.6, w(1, 8), 0.7, t_push, 0.0, t_roll, -0.3, ls(5), 0.2, ls(9), 0.5, ls(11), 0.0, ls(16), 0.2),
        blink=key(*[v for tt in (1.3, 4.0, 15.2, 24.0, 33.4, 46.0, 52.5) if tt < DUR - 1 for v in [tt - 0.066, 0, tt, 1, tt + 0.095, 0]])))
S.actor("ivy", ivy["feet"], S.track("ivy_face", ivy_face), size=0.94, lean=S.track("ivy_lean", ivy["lean"]), stride=S.track("ivy_stride", ivy["stride"]), phase=S.track("ivy_phase", ivy["phase"]),
        side=side_track(ivy_side), right=S.track("ivy_right", ivy["right"]), left=move(apple_hand, 0.06, 0, -0.04),
        look=S.track("ivy_look", sample(lambda t: 0.4 * ivy_side(t))),
        gaze=key(0, 0.2, ls(6), 0.7, w(6, 3), 0.0, ls(16), 0.3),
        blink=key(*[v for tt in (19.0, 27.3, 38.8, 49.9, 55.1) if tt < DUR - 1 for v in [tt - 0.066, 0, tt, 1, tt + 0.095, 0]]),
        **{"from": ls(5) - 0.4})

# Sweat on "He sweated."
for i, (dx, dz) in enumerate([(-0.35, 0.25), (0.3, 0.35), (-0.15, 0.45), (0.45, 0.15)]):
    t0 = w(2, 3) + 0.07 * i
    bx, by = bruno_ball(t0)
    hx, hy = bx, by - RB - 0.42
    S.ball(key(t0, P(hx, hy, 1.62), t0 + 0.55, P(hx + dx, hy - 0.1, 1.62 + dz - 0.5), e="out"),
           [0.035, 0.035, 0.05], "8fdcff", "glass", **{"from": t0, "until": t0 + 0.55})

# Seven tally marks chalked beside the slumped Bruno, then crossed out on "losses".
tally0 = P(LANE_B + 0.4, Y0 - 1.25, 0.02)
for i in range(7):
    t0 = w(4, 0) + 0.11 * i
    a = [tally0[0] + 0.11 * i, tally0[1], tally0[2]]
    S.stroke(a, [a[0] + 0.02, a[1] + 0.32, road(a[1] + 0.32) + 0.02], 0.016, "fffaf0", **{"from": t0})
S.stroke([tally0[0] - 0.08, tally0[1] + 0.05, tally0[2]], [tally0[0] + 0.78, tally0[1] + 0.3, road(tally0[1] + 0.3) + 0.02],
         0.02, "ff4a3a", **{"from": w(4, 3)})

# Chalk trail behind Ivy's ball, one stroke per leg, drawn as the ball travels.
corners = [IVY_BALL0] + list(zip(legs_x, legs_y))
leg_t = [t_leg0] + turns
for i in range(6):
    a, b = corners[i], corners[i + 1]
    t0, t1 = leg_t[i] + (0.3 if i else 0), leg_t[i + 1]
    tip = S.track(f"chalk{i}", sample(lambda t, a=a, b=b, t0=t0, t1=t1: P(*(ivy_ball(t) if t0 <= t < t1 else (b if t >= t1 else a)), 0.02)))
    S.stroke(P(a[0], a[1], 0.02), tip, 0.03, "fff6e0", **{"from": t0})
# "Zig. Zag. Zig." lights up the first three legs in turn.
for n, k in enumerate((2, 3, 4)):
    a, b = corners[n], corners[n + 1]
    S.stroke(P(a[0], a[1], 0.03), P(b[0], b[1], 0.03), 0.05, "ffd21f", material="glow", **{"from": w(10, k), "until": ls(11)})
# Bruno's straight line, for comparison.
ys = [Y0 + 0.2 + (YTOP - Y0 - 0.2) * i / 10 for i in range(11)]
for y0, y1 in zip(ys, ys[1:]):
    S.stroke(P(LANE_B, y0, 0.025), P(LANE_B, y1, 0.025), 0.035, "ff4a3a", **{"from": ls(11) + 0.2, "until": ls(14) + 0.1})

# Summit flag.
flag = P(-1.7, YTOP + 0.9, 0)
S.rod(flag, move(flag, z=1.55), 0.025, ink)
S.ball(move(flag, z=1.56), 0.045, gold)
S.tri(move(flag, 0.02, 0, 1.5), move(flag, 0.55, 0, 1.36), move(flag, 0.02, 0, 1.18), "ff3d4f")

# The snail at the summit, with its silver zigzag trail down the hill.
SN = (0.45, YTOP + 1.9)
snail0 = P(SN[0], SN[1], 0.016)
s = S.track("snail", key(0, snail0, ls(18), snail0, DUR, [snail0[0] + 0.12, snail0[1], snail0[2]], e="linear"))


def sn(x, y, z):
    return move(s, x, y, z)


bob = key(*[v for i in range(int(DUR / 0.51)) for v in [i * 0.51, 0.125 + 0.026 * (-1) ** i]])
S.ball(sn(0, 0, 0.087), [0.368, 0.136, 0.089], "a3cf4e")
S.ball(sn(0.227, 0, bob), [0.127, 0.115, 0.157], "c5ee58")
shell = sn(-0.077, 0, 0.254)
S.ball(shell, [0.22, 0.181, 0.217], "b4391d")
S.ball(move(shell, 0, -0.05), [0.206, 0.155, 0.199], "ffa82b")
for i in range(23):
    def q(j):
        a = j * 0.424
        r = 0.014 + 0.006 * j
        return move(shell, r * math.cos(a), -0.206 + 0.061 * (j / 23) ** 2, r * math.sin(a))
    S.stroke(q(i), q(i + 1), 0.014, "9e451f")
for d in (-1, 1):
    eye = sn(0.251 + d * 0.063, -0.037, key(0, 0.401, ls(18), 0.401, w(18, 8), 0.3, w(18, 8) + 0.3, 0.47, ls(19), 0.4, w(19, 5), 0.45))
    S.stroke(sn(0.22, 0, 0.176), eye, 0.022, "6f9b27")
    S.ball(eye, 0.063, white)
    S.ball(move(eye, 0.026, -0.052, 0.006), 0.033, ink)
    S.ball(move(eye, 0.035, -0.076, 0.019), 0.009, white)
S.bow(sn(0.213, -0.102, 0.173), sn(0.249, -0.129, 0.112), sn(0.298, -0.098, 0.181), 0.009, ink)
trail = [SN]
for i in range(9):
    trail.append((3.2 if i % 2 == 0 else -3.0, SN[1] - 0.4 - 1.35 * (i + 1)))
for a, b in zip(trail, trail[1:]):
    S.stroke(P(a[0], a[1], 0.012), P(b[0], b[1], 0.012), 0.012, "dff4ff", material="glass", **{"from": ls(18)})

# A giant screw twisting into a plank on the pavement for "screws spin".
SC = P(-4.55, 7.2, 0.05)
t_s0, t_s1 = ls(15) - 0.2, le(15) + 0.6
S.box([SC[0], SC[1], SC[2] + 0.12], [1.1, 0.9, 0.24], "b9824e", "wood")
spin = lambda t: 2 * math.pi * 3.0 * max(0, min(1, (t - t_s0) / (t_s1 - t_s0)))  # noqa: E731
sink = lambda t: 0.62 - 0.36 * max(0, min(1, (t - t_s0) / (t_s1 - t_s0)))   # noqa: E731
head = S.track("screw", sample(lambda t: [SC[0], SC[1], round(SC[2] + 0.24 + sink(t), 4)]))
S.rod(move(head, z=-0.6), move(head, z=0.0), 0.06, "c9ccd6", "steel", r2=0.075)
S.rod(move(head, z=0.0), move(head, z=0.07), 0.2, "dfe2ea", "steel")
for k in range(2):
    S.box(move(head, z=0.075), [0.32, 0.05, 0.02], ink, yaw=S.track(f"slot{k}", sample(lambda t, k=k: round(spin(t) + k * math.pi / 2, 4))))
pts = []
for i in range(34):
    a = i * 0.55
    pts.append(S.track(f"thread{i}", sample(lambda t, a=a, i=i: [round(0.085 * math.cos(a + spin(t)), 4), round(0.085 * math.sin(a + spin(t)), 4), round(-0.04 - i * 0.016, 4)])))
for i in range(33):
    S.stroke({"base": head, "offset": pts[i]}, {"base": head, "offset": pts[i + 1]}, 0.018, "aeb3c2")

# ---------------------------------------------------------------- cameras (native 9:16)
PI2 = math.pi / 2


def sh(t, beat, *marks, follow=None, exclude=(), **lens):
    objs = [o for o in S.items if not any(o is x for x in exclude)]
    S.shot(snap(t), beat, **travel(*marks, follow=follow, **lens), objs=objs)


b0 = P(LANE_B, Y0 + 0.55)
# 1. Bruno had one job. Full-body wide shot with the street rising behind.
sh(0, "Bruno and the giant ball at the foot of the hill",
   (0, P(LANE_B + 0.3, Y0 + 0.6, 0.85), 3.0, 5.6, 0.62, 0.1),
   (ls(1), P(LANE_B + 0.2, Y0 + 0.7, 0.9), 2.6, 5.0, 0.7, 0.12))
# 2. Get this giant ball to the top of the hill. Tilt up the street to the flag.
sh(ls(1), "The camera climbs the street to the distant flag",
   (ls(1), P(LANE_B + 0.3, Y0 + 1.0, 1.0), 2.8, 5.0, 0.45, 0.1),
   (w(1, 6), P(-0.8, 14.5, 1.3), 4.2, 8.0, 0.25, 0.14),
   (le(1) + 0.25, P(-0.6, YTOP + 0.6, 1.0), 2.6, 7.5, 0.2, 0.1))
# 3. He pushed. Profile on the push, following the ball.
sh(ls(2), "Profile push, hands on the ball, sweat flies",
   (ls(2), [-0.25, 0, 0.75], 2.6, 4.2, 1.25, 0.06),
   (w(2, 3), [-0.3, 0, 0.82], 2.1, 3.6, 1.35, 0.08),
   (w(2, 4), [-0.35, 0, 0.8], 2.4, 4.0, 1.3, 0.06), follow=bball)
# 4. Halfway up... it rolled right back down. Wider so the ball can run downhill past him.
sh(ls(3), "Halfway up the ball stalls, then rolls back down",
   (ls(3), [0, 0, 0.9], 3.6, 6.5, 1.05, 0.12),
   (t_roll, [0, 0, 0.9], 3.4, 6.2, 1.0, 0.12),
   (t_bottom + 0.3, [0, -0.6, 0.8], 4.0, 7.0, 0.9, 0.14), follow=bball)
# 5. Seven tries. Seven losses. High angle on the slumped Bruno and the tally.
sh(ls(4) - 0.15, "Seven chalk marks and a cross",
   (ls(4) - 0.15, P(LANE_B + 0.3, Y0 - 1.0, 0.5), 2.3, 4.0, 0.55, 0.62),
   (le(4) + 0.3, P(LANE_B + 0.4, Y0 - 1.05, 0.4), 1.9, 3.6, 0.6, 0.7))
# 6. Then Ivy walked by, eating an apple. She enters from the bottom of the street.
sh(ls(5) - 0.1, "Ivy strolls in with an apple",
   (ls(5) - 0.1, P(1.2, Y0 - 0.3, 0.9), 3.4, 5.0, 0.95, 0.1),
   (w(6, 0), P(-0.4, Y0 - 0.1, 0.85), 2.6, 4.4, 0.85, 0.1))
# 7. She didn't push straight up. Low view up the steep straight line.
sh(ls(6), "Ivy looks up the hill, then at the side of the road",
   (ls(6), P(-0.5, Y0 - 0.1, 0.9), 2.2, 4.2, 0.4, 0.06),
   (le(6) + 0.2, P(0.1, Y0 + 0.8, 1.0), 2.8, 5.0, 0.25, 0.1))
# 8. She pushed sideways... turned... High angle so the diagonal reads.
sh(ls(7), "First shallow leg across the road and the turn",
   (ls(7), [0.2, 0.3, -0.1], 3.6, 5.6, 0.15, 0.78),
   (le(7) + 0.3, [-0.3, 0.3, -0.1], 3.8, 5.8, 0.1, 0.8), follow=iball)
# 9. Bruno laughed. You're going the wrong way!
sh(ls(8), "Bruno laughs from the bottom of the hill",
   (ls(8), P(LANE_B - 0.3, Y0 - 0.85, 0.75), 2.0, 3.8, 0.75, 0.08),
   (le(8) + 0.2, P(LANE_B - 0.1, Y0 - 0.85, 0.8), 1.7, 3.4, 0.8, 0.08))
# 10. But her ball kept climbing. Low tracking shot with the ball.
sh(ls(9) - 0.1, "Tracking Ivy's ball up the second leg",
   (ls(9) - 0.1, [0.2, -0.5, 0.6], 2.3, 4.0, 0.35, 0.05),
   (le(9) + 0.35, [0.0, -0.4, 0.6], 2.1, 3.8, 0.2, 0.08), follow=iball)
# 11. Slowly. Easily. Zig. Zag. Zig. Overhead as the legs light up.
sh(ls(10), "Overhead: the zigzag lights up leg by leg",
   (ls(10), P(1.1, Y0 + 3.0, 0), 5.0, 8.0, 0.0, 1.2),
   (le(10) + 0.4, P(1.1, Y0 + 3.6, 0), 5.6, 9.0, 0.05, 1.28))
# 12. Straight up, the hill fought him on every step.
sh(ls(11), "Bruno tries the straight line again",
   (ls(11), [-0.3, 0, 0.8], 2.4, 4.0, 1.3, 0.06),
   (le(11) + 0.4, [-0.3, 0, 0.8], 2.2, 3.8, 1.35, 0.06), follow=bball)
# 13. The zigzag path was longer, but every step was gentler. Both routes from above the bottom.
sh(ls(12), "Both routes side by side: red straight line, white zigzag",
   (ls(12), P(-0.2, Y0 + 2.5, 0.5), 6.6, 10.0, 0.0, 0.58),
   (w(12, 9) + 0.5, P(-0.2, Y0 + 3.5, 0.5), 7.0, 11.0, 0.0, 0.64))
# 14. Same height. Less force. More steps. Ivy's easy feet.
sh(ls(13) - 0.1, "Close on Ivy: small easy steps, a bite of apple",
   (ls(13) - 0.1, [0.0, -0.5, 0.55], 1.7, 3.4, 0.3, 0.05),
   (le(13) + 0.3, [0.0, -0.5, 0.7], 1.9, 3.4, 0.25, 0.06), follow=iball)
# 15. That's why mountain roads twist like spaghetti. Straight down on the whole hill.
sh(ls(14), "Map view of the hill, a mountain road",
   (ls(14), P(0.8, 14.6, 0), 7.0, 12.0, 0.0, 1.38),
   (le(14) + 0.2, P(0.8, 14.8, 0), 6.0, 10.5, 0.0, 1.4))
# 16. and why screws spin instead of punching in.
sh(ls(15) - 0.05, "A giant screw twists into a plank",
   (ls(15) - 0.05, [SC[0], SC[1], SC[2] + 0.6], 1.6, 2.8, 0.55, 0.2),
   (le(15) + 0.4, [SC[0], SC[1], SC[2] + 0.45], 1.3, 2.4, 0.6, 0.24))
# 17. Ivy reached the top first.
sh(ls(16) - 0.25, "Ivy and her ball arrive at the flag",
   (ls(16) - 0.25, P(1.0, YTOP - 0.2, 0.85), 3.0, 4.0, 0.9, 0.1),
   (le(16) + 0.3, P(1.0, YTOP, 0.85), 2.7, 3.8, 0.95, 0.1), exclude=BRUNO_OBJS)
# 18. Bruno, eventually, second.
sh(ls(17), "Bruno staggers in, second",
   (ls(17), P(-0.4, YTOP - 1.0, 0.85), 3.2, 4.6, 0.9, 0.1),
   (le(17) + 0.5, P(0.0, YTOP - 0.2, 0.85), 3.4, 4.6, 0.95, 0.1))
# 19. And waiting for them up there... was a snail. Reveal at ground level.
sh(ls(18), "Both look down: the snail was there first",
   (ls(18), P(0.5, YTOP + 0.4, 0.9), 3.4, 4.4, 1.0, 0.12),
   (w(18, 8) - 0.1, P(0.45, YTOP + 1.5, 0.35), 1.6, 2.4, 0.5, 0.22),
   (le(18) + 0.2, [snail0[0] + 0.05, snail0[1], snail0[2] + 0.22], 1.1, 1.5, 0.4, 0.16))
# 20. It took the zigzag route. Overhead of the silver trail.
sh(ls(19), "Silver zigzag trail down the whole hill",
   (ls(19), P(0.2, YTOP - 4.0, 0), 6.4, 11.0, 0.0, 1.3),
   (w(19, 5) - 0.1, P(0.2, YTOP - 3.0, 0), 6.0, 10.0, 0.0, 1.32))
# 21. Last Tuesday. Hold on the three of them.
sh(w(19, 5) - 0.05, "Final tableau: Bruno caught out, Ivy winks, snail smug",
   (w(19, 5) - 0.05, P(-0.15, YTOP + 0.5, 0.75), 4.3, 5.4, 1.0, 0.12),
   (DUR - 0.05, P(-0.1, YTOP + 0.6, 0.7), 4.0, 5.2, 1.02, 0.13))

S.mark(t_push, w(2, 3), t_half, t_roll, t_bottom, w(4, 0), w(4, 3), w(5, 4), t_leg0, t_turn1,
       w(8, 1), w(10, 2), w(10, 3), w(10, 4), ls(15) + 0.6, t_arrive, bz_end, w(18, 8), w(19, 5))
S.write(project)

# ---------------------------------------------------------------- captions and words
caps, cur = [], []


def flush():
    if cur:
        caps.append({"text": " ".join(x["text"] for x in cur), "start": cur[0]["start"], "end": cur[-1]["end"]})
        cur.clear()


for x in WORDS:
    if cur and (x["line"] != cur[-1]["line"] or len(" ".join(c["text"] for c in cur + [x])) > 17):
        flush()
    cur.append(x)
    if re.search(r"[.!?,]$", x["text"]) and len(cur) >= 1:
        flush()
flush()
for i, c in enumerate(caps):
    nxt = caps[i + 1]["start"] if i + 1 < len(caps) else DUR
    c["start"] = round(max(0, c["start"] - 0.05), 3) if i == 0 or c["start"] - 0.05 >= caps[i - 1]["end"] else c["start"]
    c["end"] = round(min(nxt, c["end"] + 0.35), 3)
    if c["end"] - c["start"] < 0.66:
        c["end"] = round(min(nxt, c["start"] + 0.66), 3)
(project / "captions.json").write_text(json.dumps(caps, indent=1), encoding="utf-8")
(project / "words.json").write_text(json.dumps([{k: x[k] for k in ("text", "start", "end")} for x in WORDS], indent=1), encoding="utf-8")

# ---------------------------------------------------------------- score and effects
mix = Mix(DUR, 62)
note, tone, fx = mix.note, mix.tone, mix.mark
dt = 0.36
roots = [48, 53, 55, 48, 45, 53, 55, 50]
quiet = [(t_roll - 0.1, t_bottom + 0.5), (w(18, 8) - 0.6, w(19, 5) - 0.1)]
for i in range(int((DUR - 2.4) / dt)):
    t = 0.1 + i * dt
    if any(a < t < b for a, b in quiet):
        continue
    root = roots[(i // 8) % len(roots)]
    if i % 4 == 0:
        note(t, root - 12, 0.05, dt * 2.0, "bass")
    seq = [12, 19, 16, 24, 19, 16, 14, 19]
    if i % 8 not in (3, 7):
        note(t, root + seq[i % 8], 0.022, dt * 1.4, "ping", 0.4 * math.sin(i))
    if i % 2:
        tone(t, 0.07, 5200, v=0.012, k="wind")
# Pushing grunts of the ball on the road, the slide-whistle roll back, thud at the bottom.
for t in (t_push + 0.2, t_push + 1.6, t_push + 2.9):
    fx(t, "ball scrapes uphill")
    tone(t, 0.6, 70, 95, 0.06, "car")
fx(t_roll, "roll back down")
tone(t_roll, t_bottom - t_roll, 1250, 330, 0.07, "flute")
tone(t_roll, t_bottom - t_roll, 60, 40, 0.07, "car")
fx(t_bottom, "ball thuds at the bottom")
tone(t_bottom, 0.4, 120, 45, 0.12, "bass")
for i in range(4):
    tone(w(2, 3) + 0.07 * i, 0.12, 1900 + 300 * i, 2500 + 300 * i, 0.03, "ping")
for i in range(7):
    fx(w(4, 0) + 0.11 * i, "chalk tick")
    tone(w(4, 0) + 0.11 * i, 0.06, 3600, v=0.03, k="wind")
tone(w(4, 3), 0.5, 300, 150, 0.07, "duck")
fx(w(5, 6), "apple crunch")
tone(w(5, 6), 0.12, 2600, v=0.07, k="wind")
for k in (0, 1):
    tone(w(8, 1) + 0.15 * k, 0.16, 520, 470, 0.06, "duck", -0.3)
for n, k in enumerate((2, 3, 4)):
    fx(w(10, k), ["zig", "zag", "zig"][n])
    note(w(10, k), [79, 84, 79][n], 0.09, 0.4, "ping", [-0.5, 0.5, -0.5][n])
for t in turns[1:]:
    tone(t, 0.1, 880, 990, 0.025, "ping")
fx(ls(15), "screw turns")
for i in range(6):
    tone(ls(15) + 0.28 * i, 0.22, 700, 1100, 0.03, "flute", 0.3)
fx(t_arrive, "summit")
for i, n in enumerate((72, 76, 79, 84)):
    note(t_arrive + 0.1 * i, n, 0.05, 0.7, "ping")
fx(w(18, 8), "snail reveal")
note(w(18, 8), 84, 0.07, 1.0, "flute")
fx(w(19, 5), "button")
for i, n in enumerate((67, 64, 60)):
    note(w(19, 5) + 0.2 + 0.14 * i, n, 0.06, 0.5, "ping")
tone(w(19, 5) + 0.7, 0.5, 400, 250, 0.06, "duck")
mix.music[-24000:] *= np.linspace(1, 0, 24000)[:, None]
mix.write(project, voice_dir / "voice.wav")
print(json.dumps({"duration": DUR, "shots": len(S.shots), "objects": len(S.items), "captions": len(caps),
                  "t_roll": round(t_roll, 2), "t_arrive": round(t_arrive, 2), "bz_end": round(bz_end, 2)}))
