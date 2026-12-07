"""Effects: dust, sparks, splinters, flickers and shakes, each as a function of time.

Nothing here remembers the frame before. Where every mote is at time t is worked out from
where it began and how it was thrown, so a frame can be rendered alone, or the shot's
frames in any order, and come out the same.

    throw = fx.burst(400, seed=3, at=(0, 0, 1), speed=1.2)
    def tick(stage, t):
        places, there = fx.fly(throw, t - 2.0)            # thrown two seconds into the shot
        stage.motes("Dust", places[there], throw["size"][there], material=dusty)

Lengths are metres, times seconds. MOON is how hard the Moon pulls: a sixth of the Earth.
"""
import math

import numpy as np

MOON = 1.62
EARTH = 9.81


def scatter(n, seed, low, high):
    """`n` places at random in a box, from one corner to the other."""
    return np.random.default_rng(seed).uniform(low, high, (n, 3))


def ring(n, seed, middle, near, far, low=0.0, high=0.0):
    """`n` places at random round a middle, between two distances from it, and between two
    heights: where the stalks of a grove stand, or the stones round a crater."""
    rng = np.random.default_rng(seed)
    a = rng.uniform(0, 2 * math.pi, n)
    r = np.sqrt(rng.uniform(near * near, far * far, n))
    return np.stack([middle[0] + r * np.cos(a), middle[1] + r * np.sin(a), middle[2] + rng.uniform(low, high, n) if len(middle) > 2 else rng.uniform(low, high, n)], axis=1)


def burst(n, seed, at, speed=1.0, up=0.5, spread=0.05, size=(0.004, 0.012), life=(1.5, 4.0), within=0.0):
    """`n` motes thrown from a place: all ways at up to `speed`, with `up` more of it
    upwards. They start within `spread` of `at` (a number, or (x, y, z) for a box of that
    half-size; `at` may also be (n, 3) places, one for each). Each is born at some moment
    in the first `within` seconds, and lasts for a time in `life`."""
    rng = np.random.default_rng(seed)
    way = rng.normal(size=(n, 3))
    way /= np.linalg.norm(way, axis=1, keepdims=True)
    throw = way * rng.uniform(0.15, 1.0, (n, 1)) * speed
    throw[:, 2] += up * speed * rng.uniform(0.3, 1.0, n)
    start = np.asarray(at, np.float64) + rng.uniform(-1, 1, (n, 3)) * np.asarray(spread, np.float64)
    return dict(start=start, throw=throw, born=rng.uniform(0, within, n) if within else np.zeros(n),
                life=rng.uniform(life[0], life[1], n), size=rng.uniform(size[0], size[1], n), spin=rng.uniform(-360, 360, n),
                turn=rng.uniform(0, 360, n))


def fly(motes, t, pull=MOON, air=0.0, floor=None):
    """Where the motes of a `burst` are at time `t` after it, and which of them are there
    (born, and not yet gone). `pull` is how hard they fall; `air` slows them, as air does
    dust (0 for none, 2 for thick); on a `floor` (a height) they stop."""
    age = t - motes["born"]
    there = (age >= 0) & (age <= motes["life"])
    a = np.clip(age, 0, None)[:, None]
    if air > 0:
        gone = (1 - np.exp(-air * a)) / air                      # how far a throw carries against the air
        fall = pull / air * (a - gone)                          # and a fall at the speed the air allows
    else:
        gone, fall = a, 0.5 * pull * a * a
    places = motes["start"] + motes["throw"] * gone
    places[:, 2] -= fall[:, 0]
    if floor is not None:
        places[:, 2] = np.maximum(places[:, 2], floor)
    return places, there


def fade(motes, t, at_end=0.3):
    """How big each mote is at time `t`: its own size, shrinking to nothing over the last
    part of its life."""
    age = np.clip(t - motes["born"], 0, None)
    left = np.clip((motes["life"] - age) / (motes["life"] * at_end), 0, 1)
    return motes["size"] * left


def hang(n, seed, low, high, t, speed=0.02, size=(0.002, 0.006)):
    """Dust that hangs in the air of a box and wanders slowly: places and sizes at time `t`."""
    rng = np.random.default_rng(seed)
    start = rng.uniform(low, high, (n, 3))
    phase = rng.uniform(0, 2 * math.pi, (n, 3))
    rate = rng.uniform(0.2, 0.7, (n, 3))
    reach = rng.uniform(0.5, 1.5, (n, 3)) * speed / 0.45
    return start + reach * np.sin(phase + rate * t), rng.uniform(size[0], size[1], n)


def noise(t, seed=0, rate=1.0):
    """A number that wanders smoothly between -1 and 1 as `t` goes on: for a hand that is
    not steady, a flame, a light with a fault."""
    rng = np.random.default_rng(seed)
    f = rng.uniform(0.5, 1.9, 5) * rate
    p = rng.uniform(0, 2 * math.pi, 5)
    w = np.array([1.0, 0.7, 0.5, 0.35, 0.25])
    return float(np.sum(w * np.sin(2 * math.pi * f * t + p)) / w.sum())


def shake(t, strength=0.02, rate=6.0, seed=0):
    """A small move (x, y, z) to add to a camera's place at time `t`, so that it shakes."""
    return tuple(strength * noise(t, seed + i, rate) for i in range(3))


def flicker(t, seed=0, rate=9.0, depth=0.5):
    """A light's strength, from 1 - depth to 1, that flutters as a bad tube does."""
    return 1.0 - depth * 0.5 * (1 + noise(t, seed, rate)) * (0.6 + 0.4 * math.sin(2 * math.pi * rate * 3.1 * t) ** 2)


def pulse(t, every=1.0, on=0.5, soft=0.1):
    """A light that turns: 0 to 1 and back, once every `every` seconds, on for `on` of it."""
    u = (t / every) % 1.0
    rise = min(1.0, u / max(soft, 1e-6))
    fall = min(1.0, max(0.0, (on - u) / max(soft, 1e-6)))
    return max(0.0, min(rise, fall))


def smooth(t, start, length):
    """0 before `start`, 1 after `start + length`, eased in and out between."""
    u = min(1.0, max(0.0, (t - start) / max(length, 1e-9)))
    return u * u * (3 - 2 * u)


def mix(a, b, k):
    """Part way from one place (or number, or colour as numbers) to another."""
    if isinstance(a, (int, float)):
        return a + (b - a) * k
    return tuple(p + (q - p) * k for p, q in zip(a, b))


def path(points, k):
    """A place `k` of the way (0 to 1) along a smooth line through some places: for a
    camera that moves through more than two."""
    pts = np.asarray(points, np.float64)
    if len(pts) == 1:
        return tuple(pts[0])
    u = min(1.0, max(0.0, k)) * (len(pts) - 1)
    i = min(int(u), len(pts) - 2)
    f = u - i
    p0, p1, p2, p3 = pts[max(i - 1, 0)], pts[i], pts[i + 1], pts[min(i + 2, len(pts) - 1)]
    out = 0.5 * ((2 * p1) + (-p0 + p2) * f + (2 * p0 - 5 * p1 + 4 * p2 - p3) * f * f + (-p0 + 3 * p1 - 3 * p2 + p3) * f ** 3)
    return tuple(float(v) for v in out)
