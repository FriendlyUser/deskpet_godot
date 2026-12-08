"""Pao's acting, for this film: what the shots share.

A shot's `act(t)` builds a pose out of these and of the app's own moves (kit/acting.py):

    pose = moves.alive(t)                              # stood there, breathing and blinking
    pose = moves.walk(PATH, t, starts=0.5)             # waddling along a path, easing in and out
    pose = moves.face(pose, "awe", 0.8)                # a look on its face, as much of it as wanted
    pose = moves.look_at(pose, (0, 0, 44))             # head and eyes turned to a place in the set
    pose.update(moves.hop(t - 3.0, high=1.3, far=2.0)) # a slow leap, as the Moon allows

Everything is a function of the time given: no pose depends on the one before.
"""
import math

from kit import acting, fx
from kit.panda import METRE, mf

from . import world

UNIT = 1.0 / METRE                       # how many of Pao's own units make a metre
SPEED = acting.WALK * METRE              # how fast the app's waddle goes, in metres a second (about 0.7)
EYES = 0.83                              # how high his eyes are when he stands, in metres


def blinks(t, seed=0, every=3.4):
    """How far his lids are down at time t for blinks that come now and then, never quite
    evenly: about one in `every` seconds."""
    k = math.floor(t / every)
    out = 0.0
    for n in (k - 1, k):
        start = (n + 0.25 + 0.5 * (math.sin(12.9898 * (n + 7.1 * seed) + 78.233) * 43758.5453 % 1.0)) * every
        out = max(out, mf.blink(t, start))
    return out


def alive(t, seed=0, calm=1.0):
    """Stood still, but alive: he breathes, blinks, and shifts his weight a little."""
    lid = blinks(t, seed)
    return dict(breath=0.5 + 0.5 * math.sin(2 * math.pi * t / 3.2), rock=0.8 * calm * math.sin(2 * math.pi * t / 5.3 + seed),
                head_tilt=1.2 * calm * math.sin(2 * math.pi * t / 7.1 + 1.0 + seed), eyes=mf.lids(lid, 0.0))


def walk(points, t, starts=0.0, speed=SPEED, eases=0.5, lively=1.0, until=None):
    """Waddling along a path of places in the set, (x, y) or (x, y, z), from the time
    `starts`: he eases up to `speed` (metres a second) over `eases` seconds, and down again
    to stop on the last place (or at the time `until`, wherever he has got to). Gives the
    pose, with `at` and `heading`, and how far he has gone in `far` (take that out before the
    pose is used: `walked = pose.pop("far")`), and `walking`, 1 while he walks and 0 once he
    has stopped, for blending into what he does next."""
    pts = [tuple(p) + (0.0,) * (3 - len(p)) for p in points]
    total = sum(math.dist(a[:2], b[:2]) for a, b in zip(pts, pts[1:]))
    u = max(0.0, t - starts)
    # Eased in: half the speed's worth is lost over the first `eases` seconds.
    far = speed * (u - eases / 2 if u >= eases else u * u / (2 * eases))
    slows = speed * eases / 2                                   # how far before the end he starts to slow
    if until is not None:
        total = min(total, speed * (until - starts - eases))
    if far > total - slows:
        over = min(far - (total - slows), 2 * slows)            # eased out: the last stretch at a falling speed
        far = total - slows + over - over * over / (4 * slows)
    far = min(max(far, 0.0), total)
    at, heading = acting.along(pts, far)
    pose = acting.waddle(far * UNIT, lively=lively)
    return dict(pose, at=at, heading=heading, far=far, walking=0.0 if far >= total - 1e-4 or u <= 0 else 1.0)


def turned(a, b, k):
    """Part way from one heading to another, the short way round."""
    d = (b - a + 180.0) % 360.0 - 180.0
    return a + d * k


def look_at(pose, target, head=0.65, most=(60.0, 30.0)):
    """Turns his head and his eyes to a place in the set. The pose must say where he is
    (`at`, `heading`). His head does `head` of the turning, up to `most` degrees round and
    up or down, and his eyes the rest, as far as eyes go."""
    at, heading = pose.get("at", (0.0, 0.0, 0.0)), pose.get("heading", 0.0) + pose.get("yaw", 0.0)
    eye = (at[0], at[1], at[2] + EYES - pose.get("crouch", 0.0) * METRE)
    round_ = (acting.heading_to(eye, target) - heading + 180.0) % 360.0 - 180.0
    up = math.degrees(math.atan2(target[2] - eye[2], max(1e-6, math.dist(eye[:2], target[:2]))))
    yaw = max(-most[0], min(most[0], round_ * head))
    nod = max(-most[1], min(most[1], up * head))
    rest = (max(-40.0, min(40.0, round_ - yaw)), max(-30.0, min(30.0, up - nod)))
    return dict(pose, head_yaw=pose.get("head_yaw", 0.0) + yaw, head_nod=pose.get("head_nod", 0.0) - nod, look=(rest[0] * 0.07, rest[1] * 0.07))


# Looks on his face: what each sets, at full strength. `face` blends them in.
FACES = {
    "asleep": dict(eyes=mf.lids(1.0, 0.0), mouth=0.0, ears=((6, 4), (6, 4))),
    "sleepy": dict(eyes=mf.lids(0.55, 0.0), pupil=1.05, head_nod=6.0, ears=((8, 6), (8, 6))),
    "awe": dict(eyes=mf.lids(0.0, 0.0), pupil=1.22, mouth=0.26, ears=((-6, -4), (-6, -4)), head_nod=-4.0),
    "hungry": dict(eyes=mf.lids(0.2, 0.0), pupil=1.1, mouth=0.1, ears=((4, 2), (4, 2))),
    "sad": dict(eyes=mf.lids(0.45, 0.0), pupil=1.1, mouth=0.0, ears=((16, 12), (16, 12)), head_nod=14.0, bow=6.0),
    "scared": dict(eyes=mf.lids(0.0, 0.0), pupil=0.62, mouth=0.42, ears=((14, 22), (14, 22)), squash=-0.03),
    "effort": dict(eyes=mf.lids(0.8, 0.75), mouth=0.0, ears=((18, 16), (18, 16)), head_squash=0.05),
    "happy": dict(eyes=mf.lids(0.0, 0.85), mouth=0.12, ears=((-4, 0), (-4, 0))),
    "tender": dict(eyes=mf.lids(0.3, 0.0), pupil=1.2, mouth=0.03, head_tilt=7.0, ears=((4, 2), (4, 2))),
    "resolve": dict(eyes=mf.lids(0.22, 0.12), pupil=1.0, mouth=0.0, ears=((-4, -2), (-4, -2)), head_nod=-2.0),
    "wonder": dict(eyes=mf.lids(0.0, 0.0), pupil=1.3, mouth=0.14, ears=((-8, -6), (-8, -6))),
}


def face(pose, name, k=1.0):
    """The pose with a look on its face from FACES, `k` of the way there (0 to 1). What the
    pose already does with his lids is kept where it is more shut, so that he still blinks."""
    if k <= 0:
        return dict(pose)
    want = FACES[name]
    out = acting.blend(pose, dict(pose, **{key: value for key, value in want.items() if key not in ("head_nod", "head_tilt", "bow")}), min(1.0, k))
    for key in ("head_nod", "head_tilt", "bow"):
        if key in want:
            out[key] = pose.get(key, 0.0) + want[key] * min(1.0, k)
    if "eyes" in pose:
        out["eyes"] = tuple((max(a[0], b[0]), max(a[1], b[1]) if b[1] < 0.5 else b[1]) for a, b in zip(pose["eyes"], out["eyes"]))
    return out


def hop(t, high=1.0, far=0.0, pull=fx.MOON, gather=0.35):
    """A leap from where he stands, begun at t = 0: he gathers himself for `gather` seconds,
    springs, rises to `high` metres, and comes down as slowly as `pull` lets him (the Moon's
    by default), landing soft. Gives what to merge into a pose: `y` (how high he is, in his
    own units), his squash and stretch, his arms and feet; and under `far_now` how much of
    `far` (metres along his way) he has covered, and under `air` whether he is off the
    ground, both for the shot to place him with. Before 0, and after he has landed and
    settled, it gives a pose at rest."""
    rise = math.sqrt(2 * high / pull)                           # seconds from the ground to the top
    flight = 2 * rise
    if t < 0:
        return dict(far_now=0.0, air=0.0)
    if t < gather:                                              # down, and wound up
        k = mf.ramp(t, 0.0, gather)
        return dict(crouch=16.0 * k, squash=0.07 * k, bow=7.0 * k, arm_l=mf.arm(8 * k, -28 * k, 0, 8 * k), arm_r=mf.arm(8 * k, -28 * k, 0, 8 * k),
                    far_now=0.0, air=0.0)
    u = t - gather
    if u < flight:
        up = high - 0.5 * pull * (u - rise) ** 2
        going = 1.0 - u / rise                                  # 1 as he leaves, 0 at the top, -1 as he lands
        reach = mf.ramp(u, 0.0, 0.25)
        tuck = math.sin(math.pi * u / flight)
        return dict(y=up * UNIT, squash=-0.07 * max(0.0, going) + 0.02 * tuck, crouch=6.0 * tuck, bow=-4.0 * going,
                    arm_l=mf.arm(20 + 55 * reach * (0.5 + 0.5 * going), 10 * going, 0, 8), arm_r=mf.arm(20 + 55 * reach * (0.5 + 0.5 * going), 10 * going, 0, 8),
                    foot_l=(0.0, 0.0, -6.0 * going, 16.0 * tuck, 0.0), foot_r=(0.0, 0.0, 6.0 * going, 12.0 * tuck, 0.0),
                    ears=((10 * going, 14 * going), (10 * going, 14 * going)), far_now=far * u / flight, air=1.0)
    v = u - flight                                              # landed: he sinks into it, and comes up
    sink = math.exp(-5.0 * v) * math.cos(2 * math.pi * 1.1 * v)
    return dict(crouch=12.0 * sink * (sink > 0), squash=0.08 * sink, arm_l=mf.arm(14 * abs(sink), 0, 0, 6), arm_r=mf.arm(14 * abs(sink), 0, 0, 6),
                far_now=far, air=0.0)


def hop_lasts(high=1.0, pull=fx.MOON, gather=0.35):
    """How long a `hop` takes, from the start of its gathering to its landing."""
    return gather + 2 * math.sqrt(2 * high / pull)


def lying(k=1.0):
    """Laid on his back, as in the pod: `k` of the way there from stood up (he pivots about
    his middle). His back rests at the height of `at`."""
    return dict(tip=-90.0 * k, pivot=120.0)
