"""Over his shoulder, the little ship waits far below with its door open; its lamp blinks, he nods once, and sinks into a crouch.

S12. A long lens from just behind and above his right shoulder, locked off. The back of his
glass helmet is soft in the lower right, his ears dark inside it; beyond, sharp, down on the
plain: the escape pod on its legs at the foot of a dead mast, its hatch open and lit warm
inside, its cyan stripe, its gold lamp on top, and the black sky and its stars over it all. The
pod holds; its lamp blinks, and lights the dust round its feet; he gives one small, firm nod;
and he sinks into a crouch, to leap, and his helmet drops out of the bottom of the picture and
leaves the pod alone. We cut on the crouch, into the leap.

He stands where S11 has him, on the plate beside the open hatch (PLACES["crown"]), and looks
along the way down: the pod's true bearing from there. Cheats, as a cinema cheats: from here
the crown's own edge hides the plain for hundreds of metres, and a long lens that saw the pod
where it truly stands would have no sky over it. So the pod is moved further out along the same
bearing, onto a flat place on the plain, and made eight and a half times as big, to stand a
third of the picture high; and the nearest red beacon's mast, dead now, is brought in beside
it. The Earth is where the set has it, over the frame.
"""
import math

import numpy as np

from kit import fx
from kit.panda import mf

from .. import moves, props
from ..sets import moon

FRAMES = 45
SET = "moon"
CUES = {"ping": 0.917, "nod": 1.000, "crouch": 1.417}
STILLS = (0.0, 0.917, 1.125, 1.5, 1.667, 1.833)
CELL = 3.2                                   # only the top of his helmet is in, and soft

# ---------------------------------------------------------------- where everything is

HERE = moon.PLACES["crown"]["at"]            # on the plate beside the open hatch, where S11 has him
POD_WAY = 4.0                                # the bearing from him to the pod: along the way down
FACING = POD_WAY + 15.0                      # his body is turned a little to the right of it, his head round to it

# The camera: 2.5 m behind him, a little to his right, and 0.4 m over the top of his helmet,
# looking along the way down and a little down, so that the black sky is over the pod and the
# top of his helmet in the lower right. What is sharp is the pod; what is near goes soft.
EYE = (-0.48, -0.012, 1.789)
LOOK = moon._aim(EYE, 5.213, -3.6)
LENS = 85.0
BLUR = 4.0

# The pod and a dead mast beside it, cheated: far out on the plain along the way down, on
# ground flat enough for its feet, the pod a third of the picture high. Its hatch is turned
# from us towards the right, away from the sun, so that the warm doorway shows in its shade.
POD = (35.82, 519.73, -45.96)
POD_SIZE = 8.5
POD_HEADING = 36.0                           # its hatch faces bearing 144: 40 degrees round from us, to the right
MAST = (2.78, 542.83, -46.78)
MAST_SIZE = 4.3                              # its dead lamp just under the top of the picture
MAST_LAMP = 2.5
DOOR = tuple(np.add(POD, (0.0, 0.0, 2.0 * POD_SIZE)))    # where he looks: the lit doorway


# ---------------------------------------------------------------- his acting

def _nod(t):
    """One small, firm nod from the cue: down quickly, held a moment, up a little slower, and
    settled. 0 to 1, how far down."""
    start = CUES["nod"]
    down = fx.smooth(t, start, 0.12)
    up = fx.smooth(t, start + 0.2, 0.18)
    return down * (1.0 - up) - 0.12 * mf.settle(t, start + 0.38, 3.0, 6.0) * (t >= start + 0.38)


def _sink(t):
    """How far into his crouch he has gone, 0 to 1: he gathers himself from the cue, slowly at
    first and then all at once, as one does before a leap."""
    u = min(max((t - CUES["crouch"]) / 0.42, 0.0), 1.0)
    return u * u * (3.0 - 2.0 * u)


def act(t):
    sink = _sink(t)
    # His body squares up to the pod as he gathers himself: the leap is that way.
    facing = moves.turned(FACING, POD_WAY, fx.smooth(t, CUES["crouch"], 0.4))
    pose = dict(moves.alive(t, seed=7, calm=1.0 - sink), at=HERE, heading=180.0 - facing, **props.ARMS["chest"])
    pose.update(crouch=30.0 * sink, squash=0.09 * sink, bow=9.0 * sink)

    # He looks at the pod all through, its lamp and its open door; the blink brings his ears up
    # and his face to resolve; he nods once; and as he sinks his ears go back, as he gathers.
    pose = moves.look_at(pose, DOOR, head=0.65)
    pose = moves.face(pose, "wonder", 0.4 * (1.0 - fx.smooth(t, CUES["ping"], 0.2)))
    pose = moves.face(pose, "resolve", fx.smooth(t, CUES["ping"], 0.2))
    pose["head_nod"] += 11.0 * _nod(t)
    perk = mf.bump(t, CUES["ping"] + 0.02, 0.35)
    back = fx.smooth(t, CUES["crouch"] + 0.05, 0.3)
    pose["ears"] = tuple((o - 6.0 * perk + 10.0 * back, b - 8.0 * perk + 16.0 * back) for o, b in pose.get("ears", ((0.0, 0.0), (0.0, 0.0))))
    return pose


# ---------------------------------------------------------------- the camera: locked off

def camera(t):
    return dict(at=EYE, look=LOOK, lens=LENS, focus=tuple(np.add(POD, (0.0, 0.0, 2.2 * POD_SIZE))), blur=BLUR)


# ---------------------------------------------------------------- what is added, and what moves

def dress(stage):
    stage.kept["helmet"] = props.helmet(stage)
    stage.kept["capsule"] = props.capsule(stage)
    moon.pod_at(stage, POD, POD_HEADING, POD_SIZE)
    moon.pod_door(stage, 1.0)
    moon.mast_at(stage, 0, MAST, size=MAST_SIZE, lamp=MAST_LAMP)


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
