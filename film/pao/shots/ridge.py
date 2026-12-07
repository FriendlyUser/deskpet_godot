"""He floats up out of the iris, lands on the dome's crown, looks out over the dead domes, and then up at the Earth.

S10. An extreme wide from a crane just off the crown's edge, looking south over the dead plain.
The lift brings Pao up the well and he floats off it out of the open iris, in one slow,
buoyant bound, and lands softly on the plate beside it, his back to us; the dust he raises
hangs. He turns to the shattered sister dome and its torn pipeline, on his left, and his head
and shoulders go down over it; the pod's gold lamp blinks; the red lamp on the mast beside the
pod stutters and goes out, and he hangs, bowed right over, his helmet sunk to his pack; the
gold lamp is the one light left. Then his head lifts to the Earth, on his right: he
straightens, turns to it and leans back on his heels to look up at it, and stands quite still.
We only see his back, a seventh of the frame high, so his whole body does the looking.

Cheats, as a cinema cheats. The crown's own mast is taken out of the picture: it stood in front
of everything that matters. So is the crown's railing, as in S11 to S13, so that his helmet is
seen against the plain and not through the rails. The pod and one red beacon's mast are brought
round onto the plain beside the nearest sister dome, and made bigger: from up here the crown's
edge hides the ground for two hundred metres, and the true pod out there would be a speck, so
it is made nearly ten times as big, to be a fifth of the frame and read as a little ship. And
the Earth is moved into the upper right, seven times as wide as it truly is, lit from the side
the sun is on, and turned to show the face S13 shows.
"""
import math

import numpy as np

from kit import fx
from kit.panda import mf

from .. import moves, props, sky, world
from ..sets import moon

FRAMES = 75
SET = "moon"
CUES = {"blink1": 0.292, "lands": 1.125, "blink2": 1.542, "red_dies": 1.750, "looks_up": 2.083, "blink3": 2.792}
# Up out of the iris, the first blink, the top of the bound, down; over the dome at the second
# blink, the red lamp's stutter, sagged at its lowest; and up at the Earth at the third blink.
STILLS = (0.0, 0.3, 0.6, 1.125, 1.54, 1.792, 2.042, 2.79)
CELL = 3.2                                   # he is a seventh of the frame high: a coarser mesh does

# ---------------------------------------------------------------- where everything is

# The camera: 8.6 m behind where he lands and 3.35 m up, looking south (bearing 170) a little
# down, very wide. The crown's steel fills the foot of the frame, the dead plain the middle,
# and the black sky the top.
EYE = (-1.453, 6.899, 3.35)
LOOK = moon._aim(EYE, 170.0, -7.7)
LENS = 21.0

LAND = moon.bearing(225.0, 2.4, moon.HATCH_Z)    # where his feet come down: on the plate, to the right of the iris as we see it
DOMES = tuple(np.add(moon.PLACES["ruins"][0], (0.0, 0.0, 12.0)))   # the nearest sister dome, the one beside the pod
EARTH_WAY = (195.0, 8.6)                     # the Earth, for this shot: bearing and height, in degrees: all of it in the frame, clear of its top and of the horizon
EARTH_WIDE = 13.5                            # and how wide it is, in degrees (the set's is 14, the true one 2)
SPIN = 80.0                                  # which face of it is turned to us: S13's (leap.SPIN), ocean and cloud
EARTH_LAND = "#7a6448"                       # and its land drawn dry, as S13 draws it: no green on the screen but the seed's

# The pod and a mast cheated beside it, on the plain just beyond where the crown's edge hides
# the ground: the pod a fifth of the frame high, its hatch turned a little towards the camera,
# away from the sun, so that the warm doorway shows in the shade; the mast's lamp high in the
# black sky, at the top left.
POD = (137.17, -172.22, -43.70)
POD_HEADING = 162.7
POD_SIZE = 9.63
MAST = (168.19, -180.19, -43.58)
MAST_SIZE = 5.87
MAST_LAMP = 2.0                              # its lamp, not so big as the mast is made: a red point, not a red sun, that the pod's gold can match
RAILING = ("top_posts", "top_rails", "top_gate", "top_chain")    # the crown's railing, which S11 to S13 do without too
LETTERS = "#5f5c58"                          # the hatch's AIRLOCK 00, a worn grey on its steel, as S09 has it: the pod's lamp is the gold here

# The pod's gold lamp, as the camera sees it. From up here it is a speck against the sunlit
# plain, while the red lamp is against the black sky: the gold must be seen to be the one light
# left. So, as in S13, a soft gold glow hangs round it for the camera alone and blinks with it:
# a small clear point, and a wide bloom that swells on each blink. Each is (how big, in metres
# at its distance: a pixel there is a third of a metre; how bright at a blink; how soon it
# fades from its middle). LAMP is the lamp itself, and its light on the dust round the pod.
LAMP_ON = (0.22, 0.0, 4.26)                  # where the lamp is on the pod (escape_pod.forma: pod_beacon_lamp)
HALO = (2.2, 0.55, 4.0)
BLOOM = (8.5, 0.05, 6.0)
LAMP = 1.4

# ---------------------------------------------------------------- the bound

ON_LIFT = -0.45                              # his feet as the shot begins: on the lift, his helmet just out of the iris
TOP, TOP_AT = 0.66, 0.54                     # how high his feet go, and when
LANDS = CUES["lands"]
FALL = 2.0 * (TOP - LAND[2]) / (LANDS - TOP_AT) ** 2     # the pull that brings him down on time: about twice the Moon's
FRAME_TOP = moon.LIFT[1]                     # the top of the hatch's frame: where the lift stops, and he leaves it
FACE_OUT, FACE_DOWN = 305.0, 178.0           # which way he faces as he comes up (to us: his face and the seed at his chest), and as he lands (his back to us)
# Where he looks as he comes down: the plate a little ahead of where he lands. Not the place
# itself: once he is on it, it is straight under him, and a head turned to it would spin.
PLATE = tuple(np.add(LAND, np.multiply(1.2, sky.way(FACE_DOWN, 0.0))))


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

# What he does once he is down. We see only his back, a seventh of the frame high, and his head
# is in a bubble: a turn of it inside the glass does not show from here, nor does a nod alone
# (a ball turned is the same ball). What shows is where his helmet is against his pack. So his
# whole body does the looking. Round to the dome on his left and down over it, leaning to it;
# then, as the red light dies, he hangs: bowed right over, his head hung, his helmet sunk down
# to the top of his pack, and held so while the light stutters out. Then up and round to the
# Earth on his right: he straightens, rises and leans back on his heels, his helmet tipped well
# back and high over his pack, and holds it to the end. More twist is further to his left;
# more sway leans him to his left.
FACE_DOMES, FACE_EARTH = 168.0, 193.0        # his feet, turned a little to the dead dome, and then to the Earth
TWIST_DOMES, TWIST_EARTH = 12.0, -6.0        # and his shoulders further round, on his hips
SLUMP = dict(bow=10.0, crouch=5.0, squash=0.03, sway=3.0)        # over the dead dome: his shoulders drop and he leans over it, towards it
SAG = dict(bow=18.0, crouch=9.0, squash=0.04, sway=4.0)          # and hangs, bowed right over, as the last red light goes out
LIFT = dict(bow=-15.0, squash=-0.05, sway=-5.0)                  # to the Earth: he straightens, rises, and leans back on his heels, towards it
HANG, SAG_NOD = 4.0, 10.0                    # his head, down over the dome and then hung: degrees past where his eyes go
TIP = 11.0                                   # and tipped back for the Earth, past where his eyes go: the helmet well back
EARTH_LOOK = (EARTH_WAY[0], EARTH_WAY[1] + 14.0)   # where he looks for the Earth: higher than it is, as the picture has it high over him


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
    up = CUES["looks_up"]
    over = fx.smooth(t, 1.25, 0.45)                              # round to the dome and down over it, once he has landed (f30-f41)
    sag = fx.smooth(t, CUES["red_dies"], 0.22)                   # and hung, as the red light stutters out (f42-f47), held to f51
    lifts = fx.smooth(t, up + 0.12, 0.45)                        # up and round to the Earth: his body a moment after his head (f53-f63)
    slump = over * (1.0 - lifts)
    facing = moves.turned(FACE_OUT, FACE_DOWN, fx.smooth(t, 0.15, LANDS - 0.1))
    facing += (FACE_DOMES - FACE_DOWN) * slump + (FACE_EARTH - FACE_DOWN) * lifts
    down = fx.smooth(t, LANDS, 0.3)                              # how far he has come to rest on the plate
    pose = dict(moves.alive(t, seed=4, calm=0.5 * down), at=feet, heading=180.0 - facing, **props.ARMS["chest"])
    for key, value in _bound(t).items():
        pose[key] = value
    for key in ("bow", "crouch", "squash", "sway"):
        pose[key] = pose.get(key, 0.0) + SLUMP.get(key, 0.0) * slump + SAG.get(key, 0.0) * sag * (1.0 - lifts) + LIFT.get(key, 0.0) * lifts
    pose["twist"] = TWIST_DOMES * slump + TWIST_EARTH * lifts

    # Where he looks: up and out as he rises, in wonder; then down at where he will land; once
    # down, his eyes and then his head go out and down to the dead dome; at the cue they lift
    # to the Earth, and stay. Each time his eyes go first and his head follows, and his head
    # takes back what his shoulders have turned, so as to stay on what he looks at.
    eyes = np.array(feet) + np.array([0.0, 0.0, moves.EYES])
    ahead = _aim(pose, tuple(eyes + 10.0 * np.array(sky.way(facing, 12.0))), 0.6)
    landing = _aim(pose, PLATE, 0.6)
    domes = _aim(pose, DOMES, 0.65)
    earth = _aim(pose, tuple(eyes + 300.0 * np.array(sky.way(*EARTH_LOOK))), 0.7)
    to_landing, to_domes, to_earth = _shift(t, 0.5, 0.14, 0.3), _shift(t, 1.22, 0.16, 0.45), _shift(t, up - 0.04, 0.18, 0.4)
    where = ahead + (landing - ahead) * to_landing
    where = where + (domes - where) * to_domes
    where = where + (earth - where) * to_earth
    hang = (HANG * to_domes[1] + SAG_NOD * sag) * (1.0 - to_earth[1]) - TIP * to_earth[1]
    pose.update(head_yaw=float(where[0]) - pose["twist"], head_nod=float(where[1]) + hang, look=(float(where[2]), float(where[3])))

    # His face: wonder as he floats out; sad over the dead domes, more so once the red light has
    # gone; and awe at the Earth. His ears say it from behind: back and down over the dome, lower
    # as the light dies, and up for the Earth.
    gone = fx.smooth(t, CUES["red_dies"] + 0.05, 0.3)
    sad = (0.35 + 0.35 * gone) * fx.smooth(t, 1.35, 0.4) * (1.0 - fx.smooth(t, up, 0.3))
    awe = fx.smooth(t, up + 0.05, 0.4)
    pose = moves.face(pose, "wonder", 0.6 * (1.0 - fx.smooth(t, 1.3, 0.3)))
    pose = moves.face(pose, "sad", sad)
    pose = moves.face(pose, "awe", awe)
    droop = 6.0 * slump + 10.0 * sag * (1.0 - lifts) - 8.0 * lifts
    pose["ears"] = tuple((o + droop, b + droop) for o, b in pose.get("ears", ((0.0, 0.0), (0.0, 0.0))))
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
    it is moved, and on by S13's spin, so that the face of it S13 shows shows here too, bigger,
    lit from the side the sun is on, and its faint light coming from there. Its land is drawn
    dry, as S13 draws it."""
    import bpy
    from kit.stage import _aim as aim
    from kit.stage import colour
    bearing, high = EARTH_WAY
    way = np.array(sky.way(bearing, high))
    ball = stage.kept["set"]["earth"]
    ball.location = tuple(way * sky.FAR)
    ball.rotation_euler = (math.radians(23.0), 0.0, math.radians(SPIN - (bearing + 10.0)))
    k = math.tan(math.radians(EARTH_WIDE / 2.0)) / math.tan(math.radians(7.0))
    ball.scale = (k, k, k)
    # The sun is to the Earth's right as seen from here: its day side faces that way, and a
    # little towards us, so that more of it is day (as sky.DAY has it for the set's Earth).
    day = np.array(sky.way(bearing + 130.0, 12.0))
    green = np.array(colour(sky.GREEN))
    for node in ball.material_slots[0].material.node_tree.nodes:
        if node.bl_idname == "ShaderNodeVectorMath" and node.operation == "DOT_PRODUCT":
            node.inputs[1].default_value = tuple(float(v) for v in day)
        for socket in node.inputs:                                # its forests, drawn as dry land
            if socket.type == "RGBA" and not socket.is_linked and np.allclose(np.array(socket.default_value), green, atol=1e-4):
                socket.default_value = colour(EARTH_LAND)
    aim(bpy.data.objects["Earthlight"], tuple(way * 100.0), (0.0, 0.0, 0.0))


def _lamp_at():
    """Where the pod's gold lamp is, once the pod is moved and made bigger."""
    h = math.radians(POD_HEADING)
    x, y, z = (v * POD_SIZE for v in LAMP_ON)
    return np.add(POD, (x * math.cos(h) - y * math.sin(h), x * math.sin(h) + y * math.cos(h), z))


def _halo(stage, name, how):
    """A soft gold glow round the pod's lamp, for the camera alone (as S13 hangs one): brightest
    in its middle and fading to nothing at its edge, added to what is behind it. Only its side
    towards the camera glows. Its strength is set each frame, with the lamp's blink."""
    import bpy
    from kit.stage import colour
    m = bpy.data.materials.get(name) or bpy.data.materials.new(name)
    m.cycles.emission_sampling = "NONE"
    tree = m.node_tree
    tree.nodes.clear()
    add, link = tree.nodes.new, tree.links.new
    edge = add("ShaderNodeLayerWeight")
    edge.inputs["Blend"].default_value = 0.5
    inside = add("ShaderNodeMath")
    inside.operation = "SUBTRACT"
    inside.inputs[0].default_value = 1.0
    link(edge.outputs["Facing"], inside.inputs[1])
    soft = add("ShaderNodeMath")
    soft.operation = "POWER"
    soft.inputs[1].default_value = how[2]
    link(inside.outputs["Value"], soft.inputs[0])
    side = add("ShaderNodeNewGeometry")
    front = add("ShaderNodeMath")
    front.operation = "SUBTRACT"
    front.inputs[0].default_value = 1.0
    link(side.outputs["Backfacing"], front.inputs[1])
    near = add("ShaderNodeMath")
    near.operation = "MULTIPLY"
    link(soft.outputs["Value"], near.inputs[0])
    link(front.outputs["Value"], near.inputs[1])
    glow = add("ShaderNodeEmission")
    glow.inputs["Color"].default_value = colour(world.GOLD)
    strength = add("ShaderNodeMath")
    strength.name = "Strength"
    strength.operation = "MULTIPLY"
    strength.inputs[1].default_value = 0.0
    link(near.outputs["Value"], strength.inputs[0])
    link(strength.outputs["Value"], glow.inputs["Strength"])
    clear = add("ShaderNodeBsdfTransparent")
    both = add("ShaderNodeAddShader")
    link(clear.outputs["BSDF"], both.inputs[0])
    link(glow.outputs["Emission"], both.inputs[1])
    out = add("ShaderNodeOutputMaterial")
    link(both.outputs["Shader"], out.inputs["Surface"])
    # A ball of 16 rings, round at its edge however big it is in the frame.
    rings, n = 16, 32
    corners = [(0.0, 0.0, 1.0)]
    for i in range(1, rings):
        a = math.pi * i / rings
        corners += [(math.sin(a) * math.cos(2.0 * math.pi * j / n), math.sin(a) * math.sin(2.0 * math.pi * j / n), math.cos(a)) for j in range(n)]
    corners.append((0.0, 0.0, -1.0))
    corners = np.array(corners)
    last = len(corners) - 1
    faces = [(0, 1 + j, 1 + (j + 1) % n) for j in range(n)]
    for i in range(rings - 2):
        for j in range(n):
            a, b = 1 + i * n + j, 1 + i * n + (j + 1) % n
            faces += [(a, a + n, b), (b, a + n, b + n)]
    faces += [(last, 1 + (rings - 2) * n + (j + 1) % n, 1 + (rings - 2) * n + j) for j in range(n)]
    bead = stage.shape(name, corners * how[0] + _lamp_at(), np.array(faces), normals=corners, material=m)
    for seen in ("visible_diffuse", "visible_glossy", "visible_shadow", "visible_transmission", "visible_volume_scatter"):
        setattr(bead, seen, False)
    return bead


def _glints(stage):
    """The glows round the pod's lamp, as bright as the lamp is in this frame: the point as the
    lamp is, and the wide bloom only with the blink itself, so that between blinks it is gone."""
    import bpy
    lit = bpy.data.materials["pod_beacon_green"].node_tree.nodes["Glow"].inputs["Strength"].default_value / (60.0 * LAMP)
    flash = max(0.0, (lit - 0.12) / 0.88)
    bpy.data.materials["ridge_pod_halo"].node_tree.nodes["Strength"].inputs[1].default_value = HALO[1] * 60.0 * lit
    bpy.data.materials["ridge_pod_bloom"].node_tree.nodes["Strength"].inputs[1].default_value = BLOOM[1] * 60.0 * flash


def dress(stage):
    stage.kept["helmet"] = props.helmet(stage)
    stage.kept["capsule"] = props.capsule(stage)
    crown = stage.kept["set"]["crown"]
    for name in ("top_mast", "top_mast_brace_a", "top_mast_brace_b", "top_lamp_cage", "top_lamp", "top_dish", "top_dish_arm") + RAILING:
        stage.hide(crown[name])
    moon.pod_at(stage, POD, POD_HEADING, POD_SIZE)
    moon.pod_door(stage, 1.0)
    moon.mast_at(stage, 0, MAST, size=MAST_SIZE, lamp=MAST_LAMP)
    _earth(stage)
    stage.paint("hatch_paint_yellow", LETTERS, rough=0.75)
    _halo(stage, "ridge_pod_halo", HALO)
    _halo(stage, "ridge_pod_bloom", BLOOM)
    # The dust he kicks up as he lands: pale, and grains big enough to be seen from up here (a
    # grain the size of a real one is under a pixel at this distance).
    stage.kept["dust"] = stage.paint("ridge_dust", "#d8d2c6", rough=1.0)
    stage.kept["kicked"] = fx.burst(320, 10, LAND, speed=0.8, up=1.3, spread=(0.24, 0.24, 0.02), size=(0.025, 0.055), life=(1.8, 2.8))


# The last red lamp: it blinks as moon.beacons has it, a little late so that it is lit as the
# shot needs: steady from his landing, and through the pod's gold blink on frame 37, so that the
# gold blink is seen on its own. From the cue (frame 42) it stutters out, frame by frame, and is
# dark from frame 49: after that the gold lamp is the only light left blinking.
BEACON_LATE = 0.58
STUTTER = {42: 0.3, 43: 1.0, 44: 0.0, 45: 0.7, 46: 0.0, 47: 0.0, 48: 0.25}     # anything much over nothing still blooms as lit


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
    moon.pod_lamp(stage, t, k=LAMP)                              # it blinks on frames 7, 37 and 67, on the film's beat
    _glints(stage)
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
