"""Over his shoulder, the little ship waits far below with its door open; its lamp blinks, he nods once, and sinks into a crouch.

S12. A long lens from behind him and above his right shoulder, locked off. The back of his
glass helmet is soft in the lower right, his ears dark inside it and his oxygen pack under it;
beyond, sharp, down on the plain: the escape pod on its legs at the foot of a dead mast, its
hatch open and lit warm inside, its cyan stripe, its gold lamp on top, and the black sky and its
stars over it all. The pod holds; its lamp blinks, and lights the dust round its feet; he gives
one small, firm nod; and he sinks into a crouch, to leap, and his helmet sinks away into the
corner of the picture and leaves the pod almost alone. We cut on the crouch, into the leap.

He stands where S11 has him, on the plate beside the open hatch (PLACES["crown"]), and looks
along the way down: the pod's true bearing from there. The kit's check wants the middle of him
in the picture, and so it is, just: in the bottom right corner, behind his pack. That middle
stays put while he crouches, and the top of his helmet is always above it; so the helmet can
sink deep into the corner, but it cannot leave the picture altogether.

Cheats, as a cinema cheats. From here the crown's own edge hides the plain for hundreds of
metres, and a long lens that saw the pod where it truly stands would have no sky over it. So the
pod is moved further out along the same bearing, onto a flat place on the plain, and made eight
and a half times as big, to stand a third of the picture high; and the nearest red beacon's
mast, dead now, is brought in beside it. The sun is brought round to the right, low, as it is
in S10 and S13, so that the pod is lit from the right as S10 showed it, its open hatch in its
own shade. The Earth is where the set has it, over the frame. The crown's railing goes, as it
does in S13, so that nothing crosses the foot of the frame.
"""
import math

import numpy as np

from kit import fx
from kit.panda import mf

from .. import moves, props, sky
from ..sets import moon

FRAMES = 45
SET = "moon"
CUES = {"ping": 0.917, "nod": 1.000, "crouch": 1.417}
STILLS = (0.0, 0.917, 1.125, 1.5, 1.667, 1.833)
CELL = 3.2                                   # he is soft, and in a corner

# ---------------------------------------------------------------- where everything is

HERE = moon.PLACES["crown"]["at"]            # on the plate beside the open hatch, where S11 has him
POD_WAY = 4.0                                # the bearing from him to the pod: along the way down
FACING = POD_WAY + 25.0                      # his body turned a little to the right of it, his head and eyes round to it

# The camera: 7 m behind him, a little to his right as he faces, and half a metre over the top
# of his helmet, looking along the way down and a little down, so that the black sky is over
# the pod and his helmet is in the lower right. What is sharp is the pod; he is soft.
EYE = (-1.896, -4.285, 1.941)
AXIS, PITCH = 6.125, -3.6
LOOK = moon._aim(EYE, AXIS, PITCH)
LENS = 85.0
BLUR = 2.8

# The pod and a dead mast beside it, cheated: far out on the plain along the way down, on
# ground flat enough for its feet, the pod a third of the picture high. Its hatch is turned
# from us towards the left, away from the sun, so that the warm doorway shows in its shade.
POD = (36.143, 516.513, -45.899)
POD_SIZE = 8.52
POD_HEADING = -51.0                          # its hatch faces bearing 231: 45 degrees round from us, to the left
MAST = (3.315, 546.879, -46.765)
MAST_SIZE = 4.25                             # its dead lamp just under the top of the picture
MAST_LAMP = 2.5
DOOR = tuple(np.add(POD, (0.0, 0.0, 2.0 * POD_SIZE)))    # where he looks: the lit doorway
SUN = (AXIS + 95.0, 8.0)                     # the sun, for this shot: on the right, low, and a little behind us
RAILING = ("top_posts", "top_rails", "top_gate", "top_chain")    # the crown's railing, which S13 does without too


# ---------------------------------------------------------------- his acting

NOD = 15.0                                   # degrees: from behind, a smaller nod does not read


def _nod(t):
    """One small, firm nod, in degrees down: his head comes up a touch as the lamp blinks; then,
    from the cue, it goes down quickly, is held a moment, comes up a little slower, and settles."""
    ping, start = CUES["ping"], CUES["nod"]
    lift = 4.0 * fx.smooth(t, ping, start - ping) * (1.0 - fx.smooth(t, start, 0.08))
    down = fx.smooth(t, start, 0.12)
    up = fx.smooth(t, start + 0.2, 0.18)
    after = start + 0.38
    return NOD * down * (1.0 - up) - lift - (2.0 * mf.settle(t, after, 3.0, 6.0) if t >= after else 0.0)


def _sink(t):
    """How far into his crouch he has gone, 0 to 1: he gathers himself from the cue, slowly at
    first and then all at once, as one does before a leap."""
    u = min(max((t - CUES["crouch"]) / 0.42, 0.0), 1.0)
    return u * u * (3.0 - 2.0 * u)


def act(t):
    sink = _sink(t)
    pose = dict(moves.alive(t, seed=7, calm=1.0 - sink), at=HERE, heading=180.0 - FACING, **props.ARMS["chest"])
    # Down over his feet, and forward over them, as deep as he goes: the leap is a big one.
    pose.update(crouch=40.0 * sink, squash=0.12 * sink, bow=24.0 * sink)

    # He looks at the pod all through, its lamp and its open door; the blink brings his ears up
    # and his face to resolve; he nods once; and as he sinks his ears go back, as he gathers.
    pose = moves.look_at(pose, DOOR, head=0.65)
    pose = moves.face(pose, "wonder", 0.4 * (1.0 - fx.smooth(t, CUES["ping"], 0.2)))
    pose = moves.face(pose, "resolve", fx.smooth(t, CUES["ping"], 0.2))
    nod = _nod(t)
    pose["head_nod"] += nod
    dip = max(nod, 0.0) / NOD                                    # and a firm nod takes his shoulders down a little too
    pose["bow"] += 4.0 * dip
    pose["crouch"] += 3.0 * dip
    perk = mf.bump(t, CUES["ping"] + 0.02, 0.35)
    back = fx.smooth(t, CUES["crouch"] + 0.05, 0.3)
    pose["ears"] = tuple((o - 10.0 * perk + 10.0 * back, b - 12.0 * perk + 16.0 * back) for o, b in pose.get("ears", ((0.0, 0.0), (0.0, 0.0))))
    return pose


# ---------------------------------------------------------------- the camera: locked off

def camera(t):
    return dict(at=EYE, look=LOOK, lens=LENS, focus=tuple(np.add(POD, (0.0, 0.0, 2.2 * POD_SIZE))), blur=BLUR)


# ---------------------------------------------------------------- what is added, and what moves

def _sun(stage):
    """The sun brought round to the right of the camera, low."""
    import bpy
    from kit.stage import _aim
    _aim(bpy.data.objects["Sun"], tuple(np.array(sky.way(*SUN)) * 100.0), (0.0, 0.0, 0.0))


def dress(stage):
    stage.kept["helmet"] = props.helmet(stage)
    stage.kept["capsule"] = props.capsule(stage)
    crown = stage.kept["set"]["crown"]
    for name in RAILING:                                         # as S13 has it: nothing across the foot of the frame
        stage.hide(crown[name])
    moon.pod_at(stage, POD, POD_HEADING, POD_SIZE)
    moon.pod_door(stage, 1.0)
    moon.mast_at(stage, 0, MAST, size=MAST_SIZE, lamp=MAST_LAMP)
    _sun(stage)


def tick(stage, t):
    helmet, capsule = stage.kept["helmet"], stage.kept["capsule"]
    moon.iris(stage, 1.0)
    moon.lift(stage, 1.0)
    moon.beacons(stage, t, alive=0.0)                           # the last red lamp went out in S10
    moon.plumes(stage, t, pane=0.0)
    moon.alarm(stage, t, k=0.0)
    moon.pod_lamp(stage, t)                                      # it blinks on frame 22, on the film's beat
    props.wear(stage, helmet, on=1.0, t=t)
    props.mirror(stage, helmet)
    props.visor(stage, helmet, k=1.0, text="O2 100")
    props.carry(stage, capsule, how="chest", t=t)
    props.frost(stage, capsule, k=0.0)
    props.readout(stage, capsule, k=1.0)
    props.glow(stage, capsule, k=1.5)
