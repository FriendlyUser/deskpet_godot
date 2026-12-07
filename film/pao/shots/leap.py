"""He bounds up off the ridge and hangs against the face of the Earth, the seed glowing at his chest, looking down to the pod's gold light.

S13, the last shot. A lock-off, very low on the crown's steel, looking up: the crown's heavy
ring along the foot of the frame, the black sky and its stars at the left, where the title
comes, and the Earth huge in the upper middle. Pao springs up into the frame from behind the
ring at the lower right, rises slowly across the Earth from right to left, his arms floating up
off the capsule and closing round it again, his feet paddling, and near the top he turns slowly
over, hanging there, looking down and to the left at the pod's gold lamp. One tiny rumble at
the end, and the film ends on this picture.

Cheats, as a cinema cheats. The Earth is moved to the upper middle and made about fifteen times
as wide as it truly is, its day side turned towards us. The sun is brought round behind the
camera on its right, low, to light his white fur; the Earth's light is made stronger, for a
blue rim round him. The railing round the crown is taken away: the camera stands where it
would be. The pod is brought up until its gold lamp just shows over the ring, low on the left,
and the lamp is given a soft halo so that it reads on a phone. His leap rises as a leap does,
but slows towards its top more than the Moon would let it, so that he hangs there to the end.
"""
import math

import numpy as np

from kit import fx
from kit.panda import METRE, mf

from .. import moves, props, sky
from ..sets import moon

FRAMES = 90
SET = "moon"
CUES = {"leap": 0.000, "title": 1.000, "bell": 1.750, "rumble": 3.333}
STILLS = (0.125, 0.5, 1.0, 1.75, 2.5, 3.0, 3.333, 3.708)

# ---------------------------------------------------------------- the camera

LENS = 24.0
LOOKS = 30.0                                 # the bearing it looks along: out over the crown's edge, the pod's way off to the left
PITCH = 20.0                                 # and how far up
STANDS = 5.6                                 # how far out from the hatch it stands, on the same bearing: just short of the heavy ring
LOW = 0.055                                  # how high its lens is over the steel: the ring's top is a little above it, and hides the plain
ROLL = 0.0
ACROSS = 18.0 / LENS                         # half the frame's width, as a slope (a 36 mm film)
UP = ACROSS * 9.0 / 16.0                     # and half its height


def _eye():
    x, y, _ = moon.bearing(LOOKS, STANDS)
    return np.array([x, y, moon.deck(STANDS) + LOW])


def _axes():
    """Which way the camera looks, and its right and its up."""
    ahead = np.array(sky.way(LOOKS, PITCH))
    right = np.cross(ahead, (0.0, 0.0, 1.0))
    right /= np.linalg.norm(right)
    up = np.cross(right, ahead)
    r = math.radians(ROLL)
    return ahead, right * math.cos(r) + up * math.sin(r), up * math.cos(r) - right * math.sin(r)


def _seen(x, y, far):
    """The place `far` metres from the camera that it sees at (x, y) in the frame: 0 to 1 from
    the left, and from the top."""
    ahead, right, up = _axes()
    way = ahead + (2.0 * x - 1.0) * ACROSS * right + (1.0 - 2.0 * y) * UP * up
    return _eye() + far * way / np.linalg.norm(way)


def _where(p):
    """Where a place is in the frame: (x, y), 0 to 1 from the left and from the top."""
    ahead, right, up = _axes()
    d = np.asarray(p, float) - _eye()
    z = d @ ahead
    return (0.5 + 0.5 * (d @ right) / (z * ACROSS), 0.5 - 0.5 * (d @ up) / (z * UP))


def camera(t):
    eye = _eye()
    return dict(at=tuple(eye), look=tuple(eye + _axes()[0] * 10.0), lens=LENS, roll=ROLL)


# ---------------------------------------------------------------- where things are in the frame

EARTH = (0.67, 0.35)                         # the middle of the Earth, in the frame
EARTH_HIGH = 0.67                            # and how much of the frame's height it fills
POD_LAMP = (0.2, 0.86)                       # the pod's gold lamp: low on the left, just over the ring
POD_FAR = 120.0                              # how far off it is

# His leap: where the middle of him is as he leaves the steel (out of the frame, below the ring
# on the right) and at the top, and how far from the camera each is. At the top he fills two
# fifths of the frame's height.
FROM = (0.9, 1.3, 3.0)
TOP = (0.65, 0.5, 3.8)
BELLY = 92.0                                 # how high the middle of him is over his feet, in his units: he turns about it
RISE = 2.05                                  # the leap's own seconds to its top
SLOW = 0.12                                  # how fast the leap goes by the end, of its own speed: he hangs
SLOWS = (1.2, 1.6)                           # when it starts to slow, and how long it takes to
FACING = 45.0                                # how far he is turned from going left towards the camera
OVER = 48.0                                  # how far he turns over at the end, in degrees, as we see it
OVER_AT = (2.35, 1.4)                        # when he starts to, and how long it takes


def _leap_time(t):
    """The leap's own time at the shot's time t: the same at first, then slower and slower, so
    that he springs up off the steel and then hangs at the top of the leap. (The leap's speed
    falls from 1 to SLOW, eased, over SLOWS; this adds it up.)"""
    a, b = SLOWS
    u = min(max((t - a) / b, 0.0), 1.0)
    slowed = b * (u ** 3 - u ** 4 / 2.0) + max(0.0, t - a - b)
    return t - (1.0 - SLOW) * slowed


def _middle(t):
    """Where the middle of him is: thrown up off the steel, rising and slowing to the top of his
    leap, and drifting on, very slowly, past it."""
    a, b = _seen(*FROM), _seen(*TOP)
    p = _leap_time(t) / RISE
    out = a + (b - a) * np.array([p, p, 0.0])
    out[2] = a[2] + (b[2] - a[2]) * (1.0 - (1.0 - p) ** 2)
    return out


def _turn(t):
    """How he is turned, as a 3 x 3 turn of his own model's directions into the set's, and the
    pose's heading, yaw, lean and tip that make it: facing left and towards us, turned over
    about the line from the camera to him as he hangs at the top."""
    ahead, right, up = _axes()
    flat = props._unit((ahead[0], ahead[1], 0.0))
    across = props._unit((right[0], right[1], 0.0))
    face = -across * math.cos(math.radians(FACING)) - flat * math.sin(math.radians(FACING))
    heading = math.degrees(math.atan2(face[0], -face[1]))
    h = math.radians(heading)
    axes = np.array([[1.0, 0.0, 0.0], [0.0, 0.0, -1.0], [0.0, 1.0, 0.0]])      # his model's directions as the set's
    put = np.array([[math.cos(h), -math.sin(h), 0.0], [math.sin(h), math.cos(h), 0.0], [0.0, 0.0, 1.0]]) @ axes
    over = OVER * fx.smooth(t, OVER_AT[0], OVER_AT[1])
    seen = props._unit(_middle(t) - _eye())
    roll = put.T @ props._about(-seen, over) @ put                           # turned over as we see it, in his own terms
    lean = -math.degrees(math.asin(max(-1.0, min(1.0, roll[1, 0]))))
    tip = math.degrees(math.atan2(-roll[1, 2], roll[1, 1]))
    yaw = math.degrees(math.atan2(-roll[2, 0], roll[0, 0]))
    return put @ roll, heading, yaw, lean, tip


def _to_model(t, p):
    """A place in the set, in his model's own directions from the middle of him (in metres)."""
    turn = _turn(t)[0]
    return turn.T @ (np.asarray(p, float) - _middle(t))


LOOK_AT = (0.24, 0.92, 2.4)                  # where his eyes go at the end, in the frame and how far off: down and to the left, the pod's way


def _gaze(t, target, head=0.5):
    """His head's turn and nod, and his eyes' look, for looking at a place, as he is turned."""
    eyes = np.array([0.0, (196.0 - BELLY) * METRE, 0.05])
    d = _to_model(t, target) - eyes
    yaw = math.degrees(math.atan2(d[0], d[2]))
    nod = -math.degrees(math.atan2(d[1], math.hypot(d[0], d[2])))
    hy = max(-60.0, min(60.0, yaw * head))
    hn = max(-30.0, min(30.0, nod * head))
    rest = (max(-40.0, min(40.0, yaw - hy)), max(-30.0, min(30.0, -(nod - hn))))
    return np.array([hy, hn, rest[0] * 0.07, rest[1] * 0.07])


def act(t):
    turn, heading, yaw, lean, tip = _turn(t)
    middle = _middle(t)
    pose = dict(moves.alive(t, seed=7), at=tuple(middle - np.array([0.0, 0.0, BELLY * METRE])), heading=heading, stand=False,
                pivot=BELLY, yaw=yaw, lean=lean, tip=tip, **props.ARMS["chest"])
    look = _gaze(t, _seen(*LOOK_AT))
    pose.update(head_yaw=float(look[0]), head_nod=float(look[1]), look=(float(look[2]), float(look[3])))
    return pose


# ---------------------------------------------------------------- the sky, the sun, the pod

def _turning(a, b):
    """The 3 x 3 turn that takes the direction a to the direction b, the short way."""
    a, b = props._unit(a), props._unit(b)
    axis = np.cross(a, b)
    if np.linalg.norm(axis) < 1e-9:
        return np.eye(3)
    return props._about(axis, math.degrees(math.acos(max(-1.0, min(1.0, float(a @ b))))))


SUN = (135.0, 9.0)                           # the sun: so far round to the right of the camera, and so high
EARTHLIGHT = 1.2                             # the Earth's light on him, for his blue rim
RAILING = ("top_posts", "top_rails", "top_gate", "top_chain")


def _sky(stage):
    """The Earth where this shot wants it: the sky turned so that the same face of it shows,
    made big, its day side towards us and a little to the right, where the sun is; and its
    light coming from there. The sun brought round to the right."""
    import bpy
    from kit.stage import _aim
    eye = _eye()
    way = props._unit(_seen(EARTH[0], EARTH[1], 1.0) - eye)
    turn = np.eye(4)
    turn[:3, :3] = _turning(sky.EARTH, way)
    ball = stage.kept["set"]["earth"]
    ball.location = tuple(way * sky.FAR)
    ball.rotation_euler = props._matrix(turn @ props._turn(23.0, 0.0, 200.0)).to_euler()
    wide = 2.0 * math.atan(EARTH_HIGH * UP)
    k = math.tan(wide / 2.0) / math.tan(math.radians(7.0))
    ball.scale = (k, k, k)
    ahead, right, up = _axes()
    day = props._unit(-way + 0.55 * right + 0.15 * up)
    for node in ball.material_slots[0].material.node_tree.nodes:
        if node.bl_idname == "ShaderNodeVectorMath" and node.operation == "DOT_PRODUCT":
            node.inputs[1].default_value = tuple(float(v) for v in day)
    light = bpy.data.objects["Earthlight"]
    _aim(light, tuple(way * 100.0), (0.0, 0.0, 0.0))
    light.data.energy = EARTHLIGHT
    sun = np.array(sky.way(LOOKS + SUN[0], SUN[1]))
    _aim(bpy.data.objects["Sun"], tuple(sun * 100.0), (0.0, 0.0, 0.0))


def _pod(stage):
    """The pod, brought up behind the ring until its lamp shows where the frame wants it."""
    lamp = _seen(POD_LAMP[0], POD_LAMP[1], POD_FAR)
    moon.pod_at(stage, tuple(lamp - np.array([0.0, 0.0, 4.3])), heading=LOOKS + 160.0, size=1.0)
    moon.pod_door(stage, 1.0)


def dress(stage):
    stage.kept["helmet"] = props.helmet(stage)
    stage.kept["capsule"] = props.capsule(stage)
    crown = stage.kept["set"]["crown"]
    for name in RAILING:
        stage.hide(crown[name])
    _sky(stage)
    _pod(stage)


def _redo(stage):
    _sky(stage)
    _pod(stage)


# ---------------------------------------------------------------- what he wears and holds

FOLLOW = 0.35                                # how much of his head's turning the helmet takes, as in S11


def _seat(stage, helmet, t):
    """The helmet as props.wear puts it on, but turning only FOLLOW of the way with his head: it
    sits on his shoulders, and his head turns inside it. Its hose is drawn again to where its
    collar now is."""
    props.wear(stage, helmet, on=1.0, t=t)
    head, body = props._np(stage.socket("head")), props._np(stage.socket("body"))
    rel = body[:3, :3].T @ head[:3, :3]
    angle = math.degrees(math.acos(max(-1.0, min(1.0, (np.trace(rel) - 1.0) / 2.0))))
    turn = np.eye(4)
    if angle > 1e-3:
        axis = np.array([rel[2, 1] - rel[1, 2], rel[0, 2] - rel[2, 0], rel[1, 0] - rel[0, 1]])
        turn[:3, :3] = body[:3, :3] @ props._about(axis, FOLLOW * angle)
    else:
        turn[:3, :3] = body[:3, :3]
    put = props._moved(*head[:3, 3]) @ turn @ props._moved(*props.SEAT)
    helmet["helmet"].matrix_world = props._matrix(put)
    pack = props._np(helmet["pack"].matrix_world)
    a = (pack @ np.r_[props.OUTLET, 1.0])[:3]
    b = (put @ np.r_[props.PORT, 1.0])[:3]
    stage.shape("helmet_hose", *props._tube(props._bezier(a, a + pack[:3, 2] * 0.12, b + put[:3, 1] * 0.14, b, 20), 0.022))


def _hug(stage, capsule):
    """The capsule at his chest, where carry(how="chest") has it when both paws are on it: kept
    there by his body, so that it stays put while his paws float off it and close round it again."""
    body = props._np(stage.socket("body"))
    put = body @ props._moved(0.0, -0.341, 0.5 - 0.3874) @ props._moved(0.0, 0.0, -props.GRIP)
    capsule["capsule"].matrix_world = props._matrix(put)
    stage.hide(capsule["capsule"], False)


GLOW = 1.8                                   # the seed: a green spark at his chest


def tick(stage, t):
    helmet, capsule = stage.kept["helmet"], stage.kept["capsule"]
    moon.iris(stage, 1.0)
    moon.lift(stage, 1.0)
    moon.beacons(stage, t, alive=0.0)
    moon.plumes(stage, t, pane=0.0)
    moon.alarm(stage, t, k=0.0)
    moon.pod_lamp(stage, t)
    _seat(stage, helmet, t)
    props.mirror(stage, helmet)
    props.visor(stage, helmet, k=1.0, text="O2 100")
    _hug(stage, capsule)
    props.frost(stage, capsule, k=0.0)
    props.readout(stage, capsule, k=1.0)
    props.glow(stage, capsule, k=GLOW)
