"""Over his shoulder, the little ship waits far below with its door open; its lamp blinks, he nods once, and sinks into a crouch.

S12. A long lens from behind him and above his right shoulder, locked off. The whole back of
his glass helmet is soft in the right third, its white crest curving over it, his two dark
ears inside it and the top of his oxygen pack under it; beyond, sharp, down on the plain:
the escape pod on its legs at the foot of a dead mast, its hatch open and lit warm inside, its
cyan stripe, its gold lamp on top, and the black sky and its stars over it all. The pod holds;
its lamp blinks, and lights the dust round its feet; his ears prick and his head comes up a
touch; he gives one firm nod, his shoulders going down with it, so that the whole bubble bobs;
and he gathers himself for the leap, down and forward over his feet and drawn back a little to
his right, away from where he will go, and his helmet sinks into the corner of the picture and
leaves the pod nearly alone. We cut on the crouch, into the leap, which comes up from the
corner the helmet went down into.

He stands where S11 has him, on the plate beside the open hatch (PLACES["crown"]), and looks
along the way down: the pod's true bearing from there. The kit's check wants the middle of him
in the picture, and so it is, just: at the foot of the frame, behind his pack. That middle
stays put while he crouches, and the top of his helmet is always above it; so the helmet can
sink deep into the corner, until under half of it is left, but it cannot leave the picture.

Cheats, as a cinema cheats. From here the crown's own edge hides the plain for hundreds of
metres, and a long lens that saw the pod where it truly stands would have no sky over it. So the
pod is moved further out along the same bearing, onto a flat place on the plain, and made eight
and a half times as big, to stand a third of the picture high; and the nearest red beacon's
mast, dead now, is brought in beside it. The sun is brought round to the right, low, as it is
in S10 and S13, so that the pod is lit from the right as S10 showed it, its open hatch in its
own shade. The Earth is where the set has it, over the frame. The crown's railing goes, as it
does in S10, S11 and S13, so that nothing crosses the foot of the frame.
"""
import numpy as np

from kit import fx
from kit.panda import mf

from .. import moves, props, sky
from ..sets import moon

FRAMES = 45
SET = "moon"
CUES = {"ping": 0.917, "nod": 1.000, "crouch": 1.417}
STILLS = (0.0, 0.917, 1.208, 1.417, 1.667, 1.833)          # the pod alone, the blink, the nod at its deepest, up again, the gather, the last frame
CELL = 3.2                                   # he is soft, and in a corner

# ---------------------------------------------------------------- where everything is

HERE = moon.PLACES["crown"]["at"]            # on the plate beside the open hatch, where S11 has him
POD_WAY = 4.0                                # the bearing from him to the pod: along the way down
FACING = POD_WAY + 12.0                      # his body turned a little to the right of it, his head and eyes round to it

# The camera: 5.6 m behind his helmet, a little to his right as he faces, and a quarter of a
# metre over the top of it, looking along the way down and a little down, so that the black sky
# is over the pod and the whole back of his helmet sits in the right third (its middle at 0.8
# of the frame across and 0.74 down), with both his ears in it and the top of his pack under
# it: near enough for a nod to be seen through the glass. What is sharp is the pod; he is soft.
EYE = (-1.082, -2.996, 1.659)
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
LAMP = 1.6                                   # the pod's lamp, stronger than the set has it: its blink is what this shot is for, and must light the dust round its feet
RAILING = ("top_posts", "top_rails", "top_gate", "top_chain")    # the crown's railing, which S10, S11 and S13 do without too
# The helmet's crest, drawn thinner in this shot (0.4 of its width): from straight behind, soft,
# it and the pack under it line up into one pale plank through his head; thin, it is a line
# over the glass, and his head and both ears read round it.
CREST = 0.4


# ---------------------------------------------------------------- his acting

NOD = 24.0                                   # degrees down: from behind, through the glass, a smaller nod does not read
DIP = dict(crouch=12.0, squash=0.04, bow=9.0)                 # his shoulders go down with it, so that the whole bubble bobs
# The gather: down for the leap, forward over his feet, and back to his right, away from where
# he leaps. The kit stands him on his lowest point, and in a deep crouch that is his seat, not
# his feet, so the crouch alone hardly takes his helmet down: the squash and the bow do that.
GATHER = dict(crouch=60.0, squash=0.3, bow=45.0, sway=-16.0)
KEEPS = 0.7                                  # how much of the gather's bow his head takes back, to keep his eyes on the pod
TURN = 1.0                                   # how much of the turn to the pod his head does (his eyes the rest): all of it, so that the helmet's crest is seen a little from the side and curves over the dome, off the line of the pack under it


def _nod(t):
    """His nod, as three numbers from 0 to 1: how far his head has come up before it, how far
    down it is, and how far down his shoulders are with it. His head comes up a touch as the
    lamp blinks; from the cue it goes down quickly, his shoulders a frame behind it; it is held
    a moment, comes up a little slower, and goes a touch past as it settles."""
    ping, start = CUES["ping"], CUES["nod"]
    lift = fx.smooth(t, ping, start - ping) * (1.0 - fx.smooth(t, start, 0.06))
    down = fx.smooth(t, start, 0.12) * (1.0 - fx.smooth(t, start + 0.25, 0.16)) - 0.12 * mf.settle(t, start + 0.37, 3.0, 6.0)
    dip = fx.smooth(t, start + 0.04, 0.14) * (1.0 - fx.smooth(t, start + 0.27, 0.18))
    return lift, down, dip


def _gather(t):
    """How far he has gathered himself for the leap, 0 to 1: from the cue, slowly at first and
    then all at once, all the way down by frame 43; then held there, coiled, for the cut."""
    return fx.smooth(t, CUES["crouch"], 0.36)


def act(t):
    gather = _gather(t)
    lift, nod, dip = _nod(t)
    pose = dict(moves.alive(t, seed=7, calm=1.0 - gather), at=HERE, heading=180.0 - FACING, **props.ARMS["chest"])
    # His body: up a touch as the lamp blinks, his shoulders down with the nod, and then down,
    # forward and back into the gather: the leap is a big one.
    for key in ("crouch", "squash", "bow", "sway"):
        pose[key] = pose.get(key, 0.0) + DIP.get(key, 0.0) * dip + GATHER.get(key, 0.0) * gather
    pose["squash"] -= 0.02 * lift

    # He looks at the pod all through, its lamp and its open door; the blink pricks his ears
    # and brings his face to resolve; he nods once; and as he gathers his head stays up, his
    # eyes on the pod, and his ears go back.
    pose = moves.look_at(pose, DOOR, head=TURN)
    pose = moves.face(pose, "wonder", 0.4 * (1.0 - fx.smooth(t, CUES["ping"], 0.2)))
    pose = moves.face(pose, "resolve", fx.smooth(t, CUES["ping"], 0.2))
    pose["head_nod"] += NOD * nod - 5.0 * lift - KEEPS * GATHER["bow"] * gather
    perk = mf.bump(t, CUES["ping"] + 0.02, 0.35)
    back = fx.smooth(t, CUES["crouch"] + 0.05, 0.3)
    pose["ears"] = tuple((o - 10.0 * perk + 10.0 * back, b - 12.0 * perk + 18.0 * back) for o, b in pose.get("ears", ((0.0, 0.0), (0.0, 0.0))))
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
    stage.kept["helmet"]["helmet_band"].scale = (CREST, 1.0, 1.0)      # about the bubble's middle, so it stays on the glass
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
    moon.pod_lamp(stage, t, k=LAMP)                              # it blinks on frame 22, on the film's beat
    props.wear(stage, helmet, on=1.0, t=t)
    props.mirror(stage, helmet)
    props.visor(stage, helmet, k=1.0, text="O2 100")
    props.carry(stage, capsule, how="chest", t=t)
    props.frost(stage, capsule, k=0.0)
    props.readout(stage, capsule, k=1.0)
    props.glow(stage, capsule, k=1.5)
