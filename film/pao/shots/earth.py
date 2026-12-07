"""He pats the seed instead of his belly.

S11. Close on his face in the helmet, on the dome's crown, with the Earth in his visor. In the
silence his tummy rumbles; his eyes go down to it, and his free paw goes down and rests on it.
Then the paw comes up to the capsule at his chest and pats that instead, twice, and he smiles.
The pod's gold lamp blinks in his visor, the last time as a glint at its left edge, and his
eyes go to it.

The Earth is cheated for this shot: high in the sky behind the camera, so that its reflection
lies on the upper curve of his visor, clear of his eyes, and the black sky round it is what
the rest of the glass mirrors over his face. The glint is cheated too: a spark on the glass.
"""
import math

import numpy as np

from kit import fx
from kit.panda import mf

from .. import moves, props, sky, world
from ..sets import moon

FRAMES = 90
SET = "moon"
CUES = {"rumble": 1.000, "belly": 1.667, "pat1": 2.625, "pat2": 2.917, "smile": 3.125, "glint": 3.417}
STILLS = (0.75, 1.25, 1.75, 2.25, 2.625, 3.125, 3.5)

HERE = moon.PLACES["crown"]["at"]            # on the plate beside the open hatch, where he came down in S10
EARTH_BEARING, EARTH_UP = -60.0, 40.0        # where the Earth is for this shot: ahead of him, high, and behind the camera
EARTH_WIDE = 1.3                             # and how much bigger than the set has it, so that it shows in the glass
HEADING = 180.0 - EARTH_BEARING              # he faces it
POD_BEARING, POD_DOWN = EARTH_BEARING + 80.0, 14.0     # the pod is off to his right and below: where his eyes go at the end

# The camera: a slow orbit round him, from his left (the sun's side, so that his face is lit),
# a little below his face, looking up at it. Its bearing is from him; as it grows the camera
# comes round towards his front, and what his visor mirrors slides across it to our right.
ORBIT = (-94.0, -88.0)
FAR = 2.8                                    # metres from his face
HIGH = 0.66                                  # how high the camera is over his feet
AIM = 0.80                                   # and how high the point it looks at
LENS = 50.0

MIRROR = dict(flat=0.6, k=0.25)              # how big and how strong the Earth is in his visor (props.mirror)
FACE = 0.88                                  # how high his eyes are over his feet, about, for focus


# ---------------------------------------------------------------- where things are

def _ahead(far, up=0.0, side=0.0):
    """A place in front of him: `far` metres ahead, `up` above his feet, `side` to his right."""
    a = math.radians(HEADING)
    fwd = np.array([math.sin(a), -math.cos(a), 0.0])           # heading 0 faces -y, 90 faces +x
    right = np.array([-fwd[1], fwd[0], 0.0]) * -1.0
    return tuple(np.array(HERE) + fwd * far + right * side + np.array([0.0, 0.0, up]))


def _far(bearing, up, far=200.0):
    """A place far off from his eyes, on a bearing and so many degrees up (or down)."""
    eye = np.array(HERE) + np.array([0.0, 0.0, moves.EYES])
    return tuple(eye + far * np.array(sky.way(bearing, up)))


EARTH_AT = _far(EARTH_BEARING, EARTH_UP)
BELLY_AT = _ahead(0.30, 0.36)
SEED_AT = _ahead(0.34, 0.50)
POD_AT = _far(POD_BEARING, -POD_DOWN)


# ---------------------------------------------------------------- his paws

HUG_L = props.ARMS["chest"]["arm_l"]         # the far paw holds the seed to his chest all through
HUG_R = props.ARMS["chest"]["arm_r"]         # the near paw: on the seed, then his belly, then the seed
BELLY_R = mf.on_belly(1)                     # flat on his belly
OFF_R = tuple(HUG_R[i] + d for i, d in enumerate((11.0, 3.0, -7.0, 0.0))) + (0.0,)    # lifted off the seed for a pat
OFF_R2 = tuple(HUG_R[i] + d for i, d in enumerate((7.0, 2.0, -4.0, 0.0))) + (0.0,)    # and a smaller one

# (time, arm, how it gets there: "both" eases in and out, "in" speeds up into it (a pat lands),
# "out" leaves fast and slows (a paw lifted from a pat)).
PAW_R = [
    (0.00, HUG_R, "both"),
    (1.70, HUG_R, "both"),
    (2.06, BELLY_R, "both"),
    (2.42, BELLY_R, "both"),
    (2.57, OFF_R, "both"),
    (2.625, HUG_R, "in"),
    (2.77, OFF_R2, "out"),
    (2.917, HUG_R, "in"),
]


def _keyed(keys, t):
    """Where a paw is at t, between keys (time, arm, how)."""
    if t <= keys[0][0]:
        return keys[0][1]
    for (t0, a, _), (t1, b, how) in zip(keys, keys[1:]):
        if t <= t1:
            u = (t - t0) / max(t1 - t0, 1e-6)
            k = u * u if how == "in" else 1 - (1 - u) ** 2 if how == "out" else u * u * (3 - 2 * u)
            return mf.mix(a, b, k)
    return keys[-1][1]


# ---------------------------------------------------------------- his acting

def _eyes_on(pose, target, head=0.65):
    """Head turn, nod and the look of his eyes, for looking at a place."""
    seen = moves.look_at(dict(pose, head_yaw=0.0, head_nod=0.0), target, head=head)
    return np.array([seen["head_yaw"], seen["head_nod"], seen["look"][0], seen["look"][1]])


def act(t):
    pose = dict(at=HERE, heading=HEADING)
    # Breathing in the suit: a slow breath out as the shot begins, that fogs the glass.
    pose["breath"] = 0.55 + 0.45 * math.cos(2 * math.pi * t / 2.8)
    pose["rock"] = 0.6 * math.sin(2 * math.pi * t / 5.1 + 0.4)

    # Where he looks: up at the Earth; down at his belly as it rumbles (eyes first, then his
    # head); up to the seed as his paw goes to it; and at the end, after the glint, down and to
    # his right, where the pod is.
    earth = _eyes_on(pose, EARTH_AT, head=0.55)
    belly = _eyes_on(pose, BELLY_AT, head=0.6)
    seed = _eyes_on(pose, SEED_AT, head=0.55)
    pod = _eyes_on(pose, POD_AT, head=0.2)
    drop_eyes, drop_head = fx.smooth(t, 1.10, 0.20), fx.smooth(t, 1.18, 0.50)
    to_seed = fx.smooth(t, 2.36, 0.26)
    to_pod_eyes, to_pod_head = fx.smooth(t, 3.46, 0.10), fx.smooth(t, 3.52, 0.30)
    where = earth
    where = where + (belly - where) * np.array([drop_head, drop_head, drop_eyes, drop_eyes])
    where = where + (seed - where) * to_seed
    where = where + (pod - where) * np.array([to_pod_head, to_pod_head, to_pod_eyes, to_pod_eyes])
    pose.update(head_yaw=float(where[0]), head_nod=float(where[1]), look=(float(where[2]), float(where[3])))

    # The rumble: his belly quivers hard, and the rest of him gives a small start.
    u = t - CUES["rumble"]
    if u >= 0.0:
        quiver = math.sin(2 * math.pi * 6.0 * u) * math.exp(-3.2 * u) * (u < 0.9)
        pose["plump"] = 0.075 * quiver
        pose["squash"] = -0.012 * mf.bump(u, 0.0, 0.25)
    pose["bow"] = 4.0 * drop_head * (1 - to_seed) + 2.0 * to_seed

    # His paws: the far one holds the seed; the near one goes to his belly and rests there,
    # then comes up and pats the seed twice, and stays on it.
    pose["arm_l"] = HUG_L
    pose["arm_r"] = _keyed(PAW_R, t)
    pose["twist"] = -4.0 * mf.hold(t, 1.75, 2.45, 0.25)       # his shoulders turn a little with the paw

    # His face. Wonder at the Earth; a look at his belly, more puzzled than sad; tender at the
    # seed; then a smile with his eyes closed from below and his head tipped; and his eyes
    # open again at the glint, and his ears go up.
    pose = moves.face(pose, "wonder", 1.0 - fx.smooth(t, 1.05, 0.30))
    pose = moves.face(pose, "hungry", fx.smooth(t, 1.10, 0.25) * (1.0 - fx.smooth(t, 2.40, 0.25)))
    pose = moves.face(pose, "tender", fx.smooth(t, 2.40, 0.25) * (1.0 - fx.smooth(t, 3.05, 0.12)))
    smile = fx.smooth(t, CUES["smile"] - 0.06, 0.16) * (1.0 - fx.smooth(t, CUES["glint"] + 0.03, 0.08))
    pose = moves.face(pose, "happy", smile)
    pose["head_tilt"] = pose.get("head_tilt", 0.0) + 8.0 * smile + 1.0 * math.sin(2 * math.pi * t / 6.3)
    pose["head_nod"] = pose["head_nod"] - 4.0 * smile
    alert = fx.smooth(t, CUES["glint"] + 0.04, 0.10)
    pose = moves.face(pose, "wonder", 0.7 * alert)
    up = fx.smooth(t, CUES["glint"] + 0.10, 0.12)
    pose["ears"] = tuple((o - 10.0 * up, b - 12.0 * up) for o, b in pose.get("ears", ((0.0, 0.0), (0.0, 0.0))))

    # A blink as his eyes drop to his belly.
    lid = mf.blink(t, 1.16)
    (lu, ll), (ru, rl) = pose.get("eyes", ((0.0, 0.0), (0.0, 0.0)))
    pose["eyes"] = ((max(lu, lid), ll), (max(ru, lid), rl))
    # A little open-mouthed at the Earth; shut as he looks at his belly; a small smile after.
    pose["mouth"] = pose.get("mouth", 0.0)
    pose.update(props.squeeze(1.0, pose) if False else {})
    return pose


# ---------------------------------------------------------------- the camera

def camera(t):
    b = fx.mix(ORBIT[0], ORBIT[1], fx.smooth(t, -0.4, FRAMES / 24.0 + 0.8))
    a = math.radians(b)
    face = np.array(HERE) + np.array([0.0, 0.0, FACE])
    at = np.array(HERE) + np.array([FAR * math.sin(a), FAR * math.cos(a), HIGH])
    look = np.array(HERE) + np.array([0.0, 0.0, AIM])
    return dict(at=tuple(at), look=tuple(look), lens=LENS, focus=tuple(face), blur=2.8)


# ---------------------------------------------------------------- what is added, and what moves

def _sky(stage):
    """The Earth where this shot wants it, bigger, and its light from there."""
    from kit.stage import _aim
    import bpy
    way = np.array(sky.way(EARTH_BEARING, EARTH_UP))
    ball = stage.kept["set"]["earth"]
    ball.location = tuple(way * sky.FAR)
    ball.scale = (EARTH_WIDE,) * 3
    light = bpy.data.objects.get("Earthlight")
    if light is not None:
        _aim(light, tuple(way * 100.0), (0.0, 0.0, 0.0))


def _redo(stage):
    _sky(stage)


def dress(stage):
    stage.kept["helmet"] = props.helmet(stage)
    stage.kept["capsule"] = props.capsule(stage)
    _sky(stage)


def _hug(stage, capsule):
    """The capsule held to his chest by his far paw alone: where carry(how="chest") would put
    it with both paws on it, kept there by his body whatever his near paw does."""
    from kit.stage import Matrix
    body = np.array([list(r) for r in stage.socket("body")])
    put = body @ props._moved(0.0, -0.341, 0.50 - 0.3874) @ props._moved(0.0, 0.0, -props.GRIP)
    capsule["capsule"].matrix_world = props._matrix(put)
    stage.hide(capsule["capsule"], False)


def tick(stage, t):
    helmet, capsule = stage.kept["helmet"], stage.kept["capsule"]
    moon.iris(stage, 1.0)
    moon.lift(stage, 1.0)
    moon.beacons(stage, t, alive=0.0)
    moon.plumes(stage, t, pane=0.0)
    moon.alarm(stage, t, k=0.0)
    moon.lamp(stage, t)
    if stage.pao is not None:
        stage.pao.visible_glossy = True
    props.wear(stage, helmet, on=1.0, t=t)
    props.visor(stage, helmet, k=1.0, text="O2 100")
    props.mirror(stage, helmet, towards=sky.way(EARTH_BEARING, EARTH_UP), **MIRROR)
    _hug(stage, capsule)
    props.frost(stage, capsule, k=0.0)
    props.readout(stage, capsule, k=1.0)
    pats = sum(mf.kick(t, CUES[c], 7.0) for c in ("pat1", "pat2"))
    props.glow(stage, capsule, k=1.0 + 0.5 * pats)
