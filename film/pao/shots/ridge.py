"""He floats up out of the iris, lands on the dome's crown, looks out over the dead domes, and then up at the Earth.

S10. An extreme wide from a crane just off the crown's edge, looking south over the dead plain.
The lift brings Pao up the well and he floats off it out of the open iris, in one slow,
buoyant bound, and lands softly on the plate beside it; the dust he raises hangs. He looks down
and out over the shattered sister dome and its torn pipeline; the pod's gold lamp blinks, and
the red lamp on the mast beside the pod stutters and goes out. Then his head lifts to the
Earth, and he stands quite still.

Cheats, as a cinema cheats. The crown's own mast is taken out of the picture: it stood in front
of everything that matters. The pod and one red beacon's mast are brought round onto the plain
beside the nearest sister dome, and made bigger: from up here the crown's edge hides the ground
for two hundred metres, and the true pod out there would be a speck, so it is made nearly ten
times as big, to be a fifth of the frame and read as a little ship. And the Earth is moved into
the upper right, seven times as wide as it truly is, lit from the side the sun is on.
"""
import math

import numpy as np

from kit import acting, fx
from kit.panda import mf

from .. import moves, props, sky
from ..sets import moon

FRAMES = 75
SET = "moon"
CUES = {"blink1": 0.292, "lands": 1.125, "blink2": 1.542, "red_dies": 1.750, "looks_up": 2.083, "blink3": 2.792}
STILLS = (0.0, 0.3, 0.6, 1.125, 1.54, 1.75, 2.4, 2.79)
CELL = 3.2                                   # he is an eighth of the frame high: a coarser mesh does

# ---------------------------------------------------------------- where everything is

# The camera: 8.6 m behind where he lands and 3.35 m up, looking south (bearing 170) a little
# down, very wide. The crown's steel fills the foot of the frame, the dead plain the middle,
# and the black sky the top.
EYE = (-1.453, 6.899, 3.35)
LOOK = moon._aim(EYE, 170.0, -7.7)
LENS = 21.0

LAND = moon.bearing(225.0, 2.4, moon.HATCH_Z)    # where his feet come down: on the plate, to the right of the iris as we see it
DOMES = tuple(np.add(moon.PLACES["ruins"][0], (0.0, 0.0, 12.0)))   # the nearest sister dome, the one beside the pod
EARTH_WAY = (197.0, 9.5)                     # the Earth, for this shot: bearing and height, in degrees
EARTH_WIDE = 15.0                            # and how wide it is, in degrees (the set's is 14, the true one 2)

# The pod and a mast cheated beside it, on the plain just beyond where the crown's edge hides
# the ground: the pod a fifth of the frame high, its hatch turned a little towards the camera,
# away from the sun, so that the warm doorway shows in the shade; the mast's lamp high in the
# black sky, at the top left.
POD = (137.17, -172.22, -43.70)
POD_HEADING = 162.7
POD_SIZE = 9.63
MAST = (168.19, -180.19, -43.58)
MAST_SIZE = 5.87
MAST_LAMP = 3.0                              # its lamp, not so big as the mast is made: a red point, not a red sun

# ---------------------------------------------------------------- the bound

ON_LIFT = -0.45                              # his feet as the shot begins: on the lift, his helmet just out of the iris
TOP, TOP_AT = 0.66, 0.54                     # how high his feet go, and when
LANDS = CUES["lands"]
FALL = 2.0 * (TOP - LAND[2]) / (LANDS - TOP_AT) ** 2     # the pull that brings him down on time: about twice the Moon's
FRAME_TOP = moon.LIFT[1]                     # the top of the hatch's frame: where the lift stops, and he leaves it
FACE_OUT, FACE_DOWN = 305.0, 205.0           # which way he faces as he comes up (to us: his face and the seed at his chest), and as he lands


def _feet(t):
    """How high his feet are: thrown up off the lift, slowing to the top of the bound, and
    falling slowly to the plate."""
    if t < TOP_AT:
        u = t / TOP_AT
        return ON_LIFT + (TOP - ON_LIFT) * (1.0 - (1.0 - u) ** 2)
    return max(LAND[2], TOP - 0.5 * FALL * (min(t, LANDS) - TOP_AT) ** 2)


def _place(t):
    """Where his feet are: straight up out of the well, then drifting across to land."""
    s = fx.smooth(t, 0.25, LANDS - 0.25)
    return (LAND[0] * s, LAND[1] * s, _feet(t))


def _lift(t):
    """How far up the well the lift is (moon.lift's 0 to 1): under his feet until it reaches
    the top of the hatch's frame, where it stops and he floats on."""
    z = min(_feet(min(t, TOP_AT)), FRAME_TOP)
    return (z - moon.LIFT[0]) / (moon.LIFT[1] - moon.LIFT[0])


def _bound(t):
    """His body through the bound: crouched as the lift brings him up, stretched as he springs
    off it, tucked at the top, reaching down with his feet for the plate, and then the soft
    landing: he sinks into it and comes up."""
    if t < 0.22:                                                 # on the lift, gathered, then springing
        spring = fx.smooth(t, 0.1, 0.12)
        return dict(crouch=12.0 * (1.0 - spring), squash=0.05 * (1.0 - spring) - 0.06 * spring, bow=4.0 * (1.0 - spring))
    if t < LANDS:
        going = 1.0 - t / TOP_AT if t < TOP_AT else -(t - TOP_AT) / (LANDS - TOP_AT)    # 1 leaving, 0 at the top, -1 landing
        tuck = math.sin(math.pi * (t - 0.22) / (LANDS - 0.22))
        return dict(squash=-0.06 * max(0.0, going) + 0.02 * tuck, crouch=6.0 * tuck, bow=-3.0 * going,
                    foot_l=(0.0, 0.0, -6.0 * going, 16.0 * tuck, 0.0), foot_r=(0.0, 0.0, 6.0 * going, 12.0 * tuck, 0.0),
                    ears=((10.0 * going, 14.0 * going), (10.0 * going, 14.0 * going)))
    v = t - LANDS                                                # down: he sinks into it, and comes up
    sink = math.exp(-5.0 * v) * math.cos(2.0 * math.pi * 1.1 * v)
    return dict(crouch=12.0 * max(0.0, sink), squash=0.07 * sink)


# ---------------------------------------------------------------- his acting

def _aim(pose, target, head):
    """His head's turn and nod, and his eyes' look, for looking at a place: numbers to blend."""
    out = moves.look_at(dict(pose, head_yaw=0.0, head_nod=0.0), target, head=head)
    return np.array([out["head_yaw"], out["head_nod"], out["look"][0], out["look"][1]])


def _shift(t, start, eyes, head):
    """How far a look has gone over to a new place, as numbers to blend _aim's by: his eyes
    move first and quickly, from `start`; his head follows a little later, and slower."""
    return np.array([fx.smooth(t, start + 0.08, head)] * 2 + [fx.smooth(t, start, eyes)] * 2)


def act(t):
    feet = _place(t)
    facing = moves.turned(FACE_OUT, FACE_DOWN, fx.smooth(t, 0.15, LANDS - 0.1))
    down = fx.smooth(t, LANDS, 0.3)                              # how far he has come to rest on the plate
    pose = dict(moves.alive(t, seed=4, calm=0.5 * down), at=feet, heading=180.0 - facing, **props.ARMS["chest"])
    for key, value in _bound(t).items():
        pose[key] = value

    # Where he looks: up and out as he rises, in wonder; then down at where he will land; once
    # down, his eyes and then his head go out and down to the dead domes; at the cue they lift
    # to the Earth, and stay. Each time his eyes go first and his head follows.
    eyes = np.array(feet) + np.array([0.0, 0.0, moves.EYES])
    ahead = _aim(pose, tuple(eyes + 10.0 * np.array(sky.way(facing, 12.0))), 0.6)
    landing = _aim(pose, tuple(np.add(LAND, (0.0, 0.0, -0.4))), 0.6)
    domes = _aim(pose, DOMES, 0.65)
    earth = _aim(pose, tuple(eyes + 300.0 * np.array(sky.way(*EARTH_WAY))), 0.7)
    up = CUES["looks_up"]
    to_landing, to_domes, to_earth = _shift(t, 0.5, 0.14, 0.3), _shift(t, 1.22, 0.16, 0.45), _shift(t, up - 0.04, 0.18, 0.55)
    where = ahead + (landing - ahead) * to_landing
    where = where + (domes - where) * to_domes
    where = where + (earth - where) * to_earth
    pose.update(head_yaw=float(where[0]), head_nod=float(where[1]), look=(float(where[2]), float(where[3])))
    pose["twist"] = -8.0 * to_domes[0] * (1.0 - to_earth[0])       # his shoulders follow his head a little, round to the domes
    pose["bow"] = pose.get("bow", 0.0) - 3.0 * to_earth[0]         # and he leans back a little to look up

    # His face: wonder as he floats out; sad over the dead domes, more so once the red light has
    # gone; and awe at the Earth. His ears say it from behind: down for the domes, up for the Earth.
    gone = fx.smooth(t, CUES["red_dies"] + 0.05, 0.3)
    sad = (0.35 + 0.35 * gone) * fx.smooth(t, 1.35, 0.4) * (1.0 - fx.smooth(t, up, 0.3))
    awe = fx.smooth(t, up + 0.05, 0.4)
    pose = moves.face(pose, "wonder", 0.6 * (1.0 - fx.smooth(t, 1.3, 0.3)))
    pose = moves.face(pose, "sad", sad)
    pose = moves.face(pose, "awe", awe)
    if t >= LANDS:
        wobble = mf.settle(t, LANDS, 2.6, 4.0)                    # and they wobble as he lands
        pose["ears"] = tuple((o + 2.0 * wobble, b + 3.0 * wobble) for o, b in pose.get("ears", ((0.0, 0.0), (0.0, 0.0))))

    # Quite still at the end: only his breath, slow, and one slow blink as he takes it in.
    lid = max(pose["eyes"][0][0], 0.85 * mf.bump(t, 2.45, 0.3))
    pose["eyes"] = ((lid, pose["eyes"][0][1]), (lid, pose["eyes"][1][1]))
    pose["breath"] = 0.5 + 0.5 * math.sin(2.0 * math.pi * t / 3.6)
    return pose


# ---------------------------------------------------------------- the camera: locked off

def camera(t):
    return dict(at=EYE, look=LOOK, lens=LENS)


# ---------------------------------------------------------------- what is added, and what moves

def _earth(stage):
    """The Earth where this shot wants it: moved round the sky, turned about the upright as far as
    it is moved so that the same face of it shows, bigger, lit from the side the sun is on, and
    its faint light coming from there."""
    import bpy
    from kit.stage import _aim as aim
    bearing, high = EARTH_WAY
    way = np.array(sky.way(bearing, high))
    ball = stage.kept["set"]["earth"]
    ball.location = tuple(way * sky.FAR)
    ball.rotation_euler = (math.radians(23.0), 0.0, math.radians(200.0 - (bearing + 10.0)))
    k = math.tan(math.radians(EARTH_WIDE / 2.0)) / math.tan(math.radians(7.0))
    ball.scale = (k, k, k)
    # The sun is to the Earth's right as seen from here: its day side faces that way, and a
    # little towards us, so that more of it is day (as sky.DAY has it for the set's Earth).
    day = np.array(sky.way(bearing + 130.0, 12.0))
    for node in ball.material_slots[0].material.node_tree.nodes:
        if node.bl_idname == "ShaderNodeVectorMath" and node.operation == "DOT_PRODUCT":
            node.inputs[1].default_value = tuple(float(v) for v in day)
    aim(bpy.data.objects["Earthlight"], tuple(way * 100.0), (0.0, 0.0, 0.0))


def dress(stage):
    stage.kept["helmet"] = props.helmet(stage)
    stage.kept["capsule"] = props.capsule(stage)
    crown = stage.kept["set"]["crown"]
    for name in ("top_mast", "top_mast_brace_a", "top_mast_brace_b", "top_lamp_cage", "top_lamp", "top_dish", "top_dish_arm"):
        stage.hide(crown[name])
    moon.pod_at(stage, POD, POD_HEADING, POD_SIZE)
    moon.pod_door(stage, 1.0)
    moon.mast_at(stage, 0, MAST, size=MAST_SIZE, lamp=MAST_LAMP)
    _earth(stage)
    stage.kept["dust"] = stage.paint("ridge_dust", "#b8b2a6", rough=1.0)
    stage.kept["kicked"] = fx.burst(160, 10, LAND, speed=0.55, up=1.6, spread=(0.22, 0.22, 0.02), size=(0.01, 0.026), life=(1.6, 2.6))


# The last red lamp: it blinks as moon.beacons has it, a little late so that it is lit as the
# shot needs, then stutters out frame by frame and is dark from the cue on.
BEACON_LATE = 0.58
STUTTER = {36: 1.0, 37: 0.0, 38: 0.6, 39: 0.0, 40: 0.15, 41: 0.0}     # anything much over nothing still blooms as lit


def _red(stage, t):
    frame = int(round(t * 24))
    dead = frame >= round(CUES["red_dies"] * 24)
    moon.beacons(stage, t + BEACON_LATE, 0.0 if dead else 0.2)    # 0.2: only the nearest is still lit (and one out of the picture)
    if frame in STUTTER:
        stage.glows("beacon_0", 90.0 * STUTTER[frame])


def _breathing(stage, t):
    """The torn pipeline's ghost plume beside the sister dome, breathing a little harder than
    the set has it, so that it reads at this distance."""
    import bpy
    for name in ("plume_1", "plume_1_haze"):
        node = bpy.data.materials[name].node_tree.nodes["Strength"]
        node.inputs[1].default_value *= 2.2


def tick(stage, t):
    helmet, capsule = stage.kept["helmet"], stage.kept["capsule"]
    moon.iris(stage, 1.0)
    moon.lift(stage, _lift(t))
    moon.plumes(stage, t, pane=0.0)
    _breathing(stage, t)
    moon.alarm(stage, t, 0.0)
    _red(stage, t)
    moon.pod_lamp(stage, t)
    props.wear(stage, helmet, on=1.0, t=t)
    props.mirror(stage, helmet)
    props.visor(stage, helmet, k=1.0, text="O2 100")
    props.carry(stage, capsule, how="chest", t=t)
    props.frost(stage, capsule, k=0.0)
    props.readout(stage, capsule, k=1.0)
    props.glow(stage, capsule, k=2.0)                            # a spark of green at his chest, even from here

    # The dust he kicks up as he lands: thrown out and up, slowly, as nothing but the Moon's
    # pull brings it down, and settling back on the plate.
    kicked = stage.kept["kicked"]
    since = t - LANDS
    places, there = fx.fly(kicked, max(since, 0.0), pull=fx.MOON, floor=LAND[2])
    aloft = places[:, 2] > LAND[2] + 0.004                       # once back on the steel, a grain is part of the dust there
    sizes = np.where(there & aloft & (since >= 0.0), fx.fade(kicked, max(since, 0.0), at_end=0.4), 0.0)
    stage.motes("ridge_kicked", places, sizes, material=stage.kept["dust"], turn=kicked["turn"] + kicked["spin"] * max(since, 0.0))
