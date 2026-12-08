"""In the silence his tummy rumbles, and he reaches for it, then pats the seed at his chest instead.

S11. Close on him on the dome's crown, in his helmet, with the Earth in the upper curve of his
visor. His breath fogs the foot of the glass and clears. His tummy rumbles; his eyes drop to
it, and his free paw goes down and rests low on it, and his eyes stay on it. Then his eyes go
to the seed, and the paw comes up from his tummy to the capsule and pats it, twice, lifting
clear of the glass between, the seed glowing up and his head bowing on each pat; and he smiles
with his eyes shut. The pod's gold lamp blinks and catches the left edge of his visor; his
eyes open and go to it, his head turning with them, and his ears lift.

Cheats, as a cinema cheats: the Earth is moved high into the sky behind the camera for this
shot (the whole sky turned about him, so that the same face of it shows, lit the same way), and
the visor's mirror is bent so that the Earth shows big on the upper curve of the glass, clear of
his eyes, with the black sky round it over his face; the crown's mast casts no shadow across
him; the pod's blink reaches the visor from a lamp of the same gold set where the left edge of
the glass mirrors it, as the camera sees it, in each frame; the helmet turns only a third of the
way with his head, so that its collar stays off his chest; and the capsule is kept at his chest
by his body, whatever his near paw is doing. The capsule hangs a little lower in his paws than
elsewhere (they hold it higher up its glass), so that the collar's ring no longer hides the
seed and the glass round it, nor the pats; the visor's readout is moved down to the collar's
top, out of the line of his mouth. The Earth in his visor is the face of it S10 and S13 show,
its land drawn dry. The crown's railing is taken away (its rails ran across his chest and
paws), and the plain behind him, its boulders and the crown's steel are painted darker than
the set has them, so that the dead Moon lies dark and soft behind him.
"""
import math

import numpy as np

from kit import fx
from kit.panda import mf

from .. import moves, props, sky, world
from ..sets import moon

FRAMES = 90
SET = "moon"
CUES = {"rumble": 1.000, "belly": 1.667, "pat1": 2.458, "pat2": 2.917, "smile": 3.125, "glint": 3.417}
# When the pats land, for what they set off (the jar's nudge, the seed's glow): a hair before
# their cues, because 2.917 s is frame 70.008, and a kick keyed on the cue itself would first
# show on frame 71, a frame after the paw is down.
LANDS = (CUES["pat1"] - 0.01, CUES["pat2"] - 0.01)
STILLS = (0.75, 1.125, 1.917, 2.333, 2.458, 2.583, 2.917, 3.29, 3.667)  # gazing; the rumble; paw on tummy, his eyes on it; on its way up; pat; lifted clear; pat; the smile held; the look held

HERE = moon.PLACES["crown"]["at"]            # on the plate beside the open hatch, where he stands in S10
EARTH_BEARING, EARTH_UP = -60.0, 46.0        # where the Earth is, for this shot: high, and behind the camera
HEADING = 180.0 - EARTH_BEARING              # he faces it
POD = moon.PLACES["beacon"]                  # the pod's lamp, down the ridge to his right: where his eyes go at the end
LOW = -1.4                                   # and how far down his eyes go to it (units): it is down the ridge, and below the camera's eyeline

# The camera: in front of him and to his left (the sun's side, so that his face is lit), below
# his face and looking up at it, coming slowly round towards his front. Its bearings are from
# the way he faces; as it comes round, what his visor mirrors slides across the glass.
ORBIT = (-34.0, -28.0)
FAR = 3.6                                    # metres from him
HIGH = 0.3                                   # how high the camera is over his feet
AIM = 0.79                                   # and how high the place it looks at: his tummy, where his paw rests, well inside the frame, and the top of his helmet clear of its edge
LENS = 50.0
SIDE = 0.32                                  # how far to the left of him it looks, in metres: he stands on the right third
EYES = (0.28, 0.86)                          # his eyes, from his feet: so far forward, and so high. What is sharp
BLUR = 1.4                                   # and how soft what is not: the dead Moon behind him goes soft

# The Earth in his visor. Where the glass would mirror it of itself, it would lie over his
# white brow and be lost; so the mirror is bent (as props.mirror bends it, by its "Aim" and
# "Flat") to show it on the upper curve of the glass in front of his brow, where the dark of
# the helmet is behind it, as big as BIG makes it. It slides a little across the glass as the
# camera comes round: (degrees round to his right, degrees up) from the middle of the visor.
EARTH_ON = ((-1.0, 31.0), (6.0, 35.0))
BIG = 5.4
GLASS = 0.25                                 # how much the visor mirrors, straight on (props.MIRROR is 0.2)
GLOW = 1.5                                   # how strongly the seed glows (props.glow)
PAT_LAMP = 60.0                              # and how much more its lamp gives as each pat lands (in props.glow's k): its skin is already as bright as it goes, so the pulse is the green that washes over the glass and his paw, and in the Moon's hard sun it takes this much (at 8 it did not show)
EARTH_WIDE = 1.0                             # how much bigger the Earth is than the set has it
SPIN = 80.0                                  # which face of the Earth is turned to him: S10's and S13's (leap.SPIN), ocean and cloud
EARTH_LAND = "#7a6448"                       # and its land drawn dry, as S10 and S13 draw it: no green on the screen but the seed's

# How he holds things in this shot. His paws are round the capsule as props.ARMS "chest" has
# them (as in S10 and S13), but they hold it higher up its glass than carry() does, so that it
# hangs lower, its seed and the glass round it clear of the helmet's collar: seen from below,
# the collar's ring hides what is under it.
HELD_AT = 0.21                               # how high up the jar his paws hold it (props.GRIP is 0.16): just under its dome
READOUT_DOWN = 0.05                          # the visor's readout lower than props.helmet has it, metres: on the top of the collar, under his chin


# ---------------------------------------------------------------- places, from where he stands

def _way(bearing, up=0.0):
    return np.array(sky.way(bearing, up))


def _from_eyes(way, far):
    eye = np.array(HERE) + np.array([0.0, 0.0, moves.EYES])
    return tuple(eye + far * np.asarray(way))


EARTH_AT = _from_eyes(_way(EARTH_BEARING, EARTH_UP), 300.0)
BELLY_AT = _from_eyes(_way(EARTH_BEARING - 39.0, -58.0), 0.61)      # his near paw, low on his tummy, down to his left
SEED_AT = _from_eyes(_way(EARTH_BEARING, -49.0), 0.52)              # the seed in the capsule at his chest


# ---------------------------------------------------------------- his paws

HUG = props.ARMS["chest"]["arm_l"]           # the far paw holds the seed to his chest all through
NEAR = props.ARMS["chest"]["arm_r"]          # the near paw: on the seed, then his tummy, then the seed again
# Found with mf.reach (in the upper body's units: across to his left, up, forwards), the elbow
# never past 28 degrees. The capsule's middle line is 81 forward; its glass is 14 across.
BELLY = (-27.5, 25.9, 4.4, 28.0, 0.0)        # flat on his tummy, low on the side nearest us: palm at (48, 74, 59), beside the capsule's foot
LIFT = (-27.6, 32.1, 1.2, 28.0, 0.0)         # just off it, as it lifts
DOWN = (-12.5, 38.5, 20.8, 28.0, 0.0)        # on its way down to his tummy, or up from it
OUT = (-17.3, 54.0, 21.2, 28.0, 0.0)         # off the seed, out to the side
UP = (-12.1, 59.9, 19.2, 10.0, 0.0)          # lifted clear of the glass to pat, out to the side over his white tummy: 14 cm off it, under the collar
UP2 = (-16.2, 61.5, 13.2, 10.0, 0.0)         # and a little further, as it hangs there
PAT = (-26.0, 51.2, 25.2, 28.0, 0.0)         # on the glass, by the seed: palm at (18, 106, 82)
REST = (-26.6, 52.9, 24.7, 28.0, 0.0)        # and it stays there, on the glass

# The near paw's keys: (seconds, arm, how it comes in). "ease" eases in and out; "fall" speeds
# up into the key (a paw that lands); "rise" leaves the last key fast and slows into this one.
PAW = [
    (0.00, NEAR, "ease"),
    (1.30, NEAR, "ease"),
    (1.42, OUT, "rise"),                              # it comes off the seed, out to the side...
    (1.56, DOWN, "ease"),
    (CUES["belly"], BELLY, "fall"),                   # ...and lands low on his tummy,
    (2.17, BELLY, "ease"),                            # and rests there, his eyes on it
    (2.25, LIFT, "rise"),                             # then up off it,
    (2.32, DOWN, "ease"),
    (2.39, UP, "ease"),                               # up beside the seed,
    (CUES["pat1"], PAT, "fall"),                      # and down on the glass: pat
    (2.583, UP, "rise"),                              # lifted clear,
    (2.83, UP2, "ease"),                              # held up a moment,
    (CUES["pat2"], PAT, "fall"),                      # and down again: pat
    (3.06, REST, "ease"),                             # and it stays there
]
PATTED = 8.0                                 # how far his head bows with each pat, in degrees, as one does patting a baby


def _paw(keys, t):
    """Where the near paw is at time t, between its keys."""
    if t <= keys[0][0]:
        return keys[0][1]
    for (t0, a, _), (t1, b, how) in zip(keys, keys[1:]):
        if t <= t1:
            u = (t - t0) / max(t1 - t0, 1e-6)
            k = u * u if how == "fall" else 1.0 - (1.0 - u) ** 2 if how == "rise" else u * u * (3.0 - 2.0 * u)
            return mf.mix(a, b, k)
    return keys[-1][1]


def _quick(t, start, length):
    """0 before `start`, 1 after `start + length`: fast at first and slowing into the end, as a
    head goes that a sudden light has turned."""
    u = min(1.0, max(0.0, (t - start) / length))
    return 1.0 - (1.0 - u) ** 2


# ---------------------------------------------------------------- his acting

def _seen(pose, target, head):
    """His head's turn and nod, and his eyes' look, for looking at a place, as numbers to blend.
    The helmet turns with his head, so his head does little of it: his eyes do the most."""
    out = moves.look_at(dict(pose, head_yaw=0.0, head_nod=0.0), target, head=head)
    return np.array([out["head_yaw"], out["head_nod"], out["look"][0], out["look"][1]])


def act(t):
    pose = dict(at=HERE, heading=HEADING)
    # He breathes out as the shot begins (it fogs the foot of his visor), and slowly on.
    pose["breath"] = 0.5 + 0.5 * math.cos(2.0 * math.pi * t / 3.2)
    pose["rock"] = 0.6 * math.sin(2.0 * math.pi * t / 5.3 + 0.4)

    # Where he looks: up at the Earth; at his tummy as it rumbles, eyes first and then his
    # head; at the seed, before his paw goes to it; and two frames after the glint, down to his
    # right, where the pod is: his eyes first, flicking well down, as at a light low to one
    # side (we cut to what he sees); his head only starting to follow.
    earth = _seen(pose, EARTH_AT, 0.2)
    belly = _seen(pose, BELLY_AT, 0.3)
    seed = _seen(pose, SEED_AT, 0.3)
    pod = _seen(pose, POD, 0.45)
    pod[3] = min(pod[3], LOW)
    rumble, glint = CUES["rumble"], CUES["glint"]
    eyes, head = fx.smooth(t, rumble + 0.05, 0.14), fx.smooth(t, rumble + 0.12, 0.45)
    to_seed_eyes, to_seed = fx.smooth(t, 2.10, 0.10), fx.smooth(t, 2.16, 0.30)
    # The glint: a frame after it his eyes go to it, and his head with them, quickly, so that
    # the look is held for the last five frames before the cut.
    to_pod_eyes, to_pod = fx.smooth(t, glint + 0.03, 0.05), _quick(t, glint + 0.03, 0.13)
    where = earth + (belly - earth) * np.array([head, head, eyes, eyes])
    where = where + (seed - where) * np.array([to_seed, to_seed, to_seed_eyes, to_seed_eyes])
    where = where + (pod - where) * np.array([to_pod, to_pod, to_pod_eyes, to_pod_eyes])
    pose.update(head_yaw=float(where[0]), head_nod=float(where[1]), look=(float(where[2]), float(where[3])))
    pose["bow"] = 4.0 * head * (1.0 - to_seed) + 2.0 * to_seed

    # The rumble: his tummy quivers hard, and dies away; all of him gives a little start.
    u = t - rumble
    if u >= 0.0:
        pose["plump"] = 0.08 * math.sin(2.0 * math.pi * 7.0 * u) * math.exp(-3.0 * u)
        pose["squash"] = -0.015 * mf.bump(u, 0.0, 0.3)

    # His paws: the far one holds the seed to his chest; the near one goes down to his tummy
    # and rests there, then comes up and pats the seed, twice, and stays. His head bows with
    # each pat, and the whole of him gives with it.
    pose["arm_l"] = HUG
    pose["arm_r"] = _paw(PAW, t)
    pats = mf.bump(t, CUES["pat1"] - 0.06, 0.24) + mf.bump(t, CUES["pat2"] - 0.06, 0.24)
    pose["squash"] = pose.get("squash", 0.0) + 0.015 * pats

    # His face: wonder at the Earth; at the rumble, a hungry look at his tummy; tender as he
    # looks at the seed; then a smile, his eyes shut quickly from below and his head tipped,
    # held until the glint; two frames after it his eyes open wide, and his ears go up.
    hungry = fx.smooth(t, rumble + 0.04, 0.25) * (1.0 - fx.smooth(t, 2.12, 0.25))
    tender = fx.smooth(t, 2.12, 0.25) * (1.0 - fx.smooth(t, CUES["smile"] - 0.08, 0.10))
    smile = fx.smooth(t, CUES["smile"] - 0.07, 0.10) * (1.0 - fx.smooth(t, glint + 0.02, 0.06))
    alert = fx.smooth(t, glint + 0.03, 0.06)
    pose = moves.face(pose, "wonder", max(0.0, 1.0 - hungry - tender - smile - alert))
    pose = moves.face(pose, "hungry", hungry)
    pose = moves.face(pose, "tender", tender)
    pose = moves.face(pose, "happy", smile)
    pose = moves.face(pose, "wonder", alert)
    tipped = fx.smooth(t, CUES["smile"] - 0.07, 0.14) * (1.0 - fx.smooth(t, glint + 0.03, 0.14))     # his head comes upright a little more slowly than his eyes open
    pose["head_tilt"] = pose.get("head_tilt", 0.0) + 9.0 * tipped + 1.2 * math.sin(2.0 * math.pi * t / 6.7 + 1.0)
    pose["head_nod"] += 3.0 * smile * (1.0 - alert) - 3.0 * alert + PATTED * pats    # his head comes up a little as his eyes open
    up = fx.smooth(t, glint + 0.05, 0.10)
    pose["ears"] = tuple((o - 12.0 * up, b - 14.0 * up) for o, b in pose.get("ears", ((0.0, 0.0), (0.0, 0.0))))

    # Blinks: one early in the long look, and one as his eyes drop to his tummy.
    lid = max(mf.blink(t, 0.22), mf.blink(t, rumble + 0.06))
    (lu, ll), (ru, rl) = pose.get("eyes", ((0.0, 0.0), (0.0, 0.0)))
    pose["eyes"] = ((max(lu, lid), ll), (max(ru, lid), rl))
    return pose


# ---------------------------------------------------------------- the camera

def camera(t):
    b = math.radians(EARTH_BEARING + fx.mix(ORBIT[0], ORBIT[1], fx.smooth(t, -0.5, FRAMES / 24.0 + 1.0)))
    base = np.array(HERE)
    at = base + np.array([FAR * math.sin(b), FAR * math.cos(b), HIGH])
    # It looks a little to the left of him, so that he is on the right third of the picture
    # with the black sky he looks into before him.
    left = np.array([math.cos(b), -math.sin(b), 0.0])
    look = base + np.array([0.0, 0.0, AIM]) + SIDE * left
    ahead = _way(EARTH_BEARING) * EYES[0]
    eyes = base + ahead + np.array([0.0, 0.0, EYES[1]])
    return dict(at=tuple(at), look=tuple(look), lens=LENS, focus=tuple(eyes), blur=BLUR)


# ---------------------------------------------------------------- the sky, turned

def _turning(a, b):
    """The 3 x 3 turn that takes the direction a to the direction b, the short way."""
    a, b = props._unit(a), props._unit(b)
    axis = np.cross(a, b)
    if np.linalg.norm(axis) < 1e-9:
        return np.eye(3)
    return props._about(axis, math.degrees(math.acos(max(-1.0, min(1.0, float(a @ b))))))


def _sky(stage):
    """The Earth where this shot wants it: the sky turned about him, so that the face of it S10
    and S13 show is the face turned to him, lit the same way, and its light comes from there.
    Its land is drawn dry, as theirs is."""
    import bpy
    from kit.stage import _aim, colour
    way = _way(EARTH_BEARING, EARTH_UP)
    turn = np.eye(4)
    turn[:3, :3] = _turning(sky.EARTH, way)
    ball = stage.kept["set"]["earth"]
    ball.location = tuple(way * sky.FAR)
    ball.rotation_euler = props._matrix(turn @ props._turn(23.0, 0.0, SPIN)).to_euler()
    ball.scale = (EARTH_WIDE,) * 3
    green = np.array(colour(sky.GREEN))
    for node in ball.material_slots[0].material.node_tree.nodes:
        if node.bl_idname == "ShaderNodeVectorMath" and node.operation == "DOT_PRODUCT":
            node.inputs[1].default_value = tuple(float(v) for v in turn[:3, :3] @ props._unit(sky.DAY))
        for socket in node.inputs:                                # its forests, drawn as dry land
            if socket.type == "RGBA" and not socket.is_linked and np.allclose(np.array(socket.default_value), green, atol=1e-4):
                socket.default_value = colour(EARTH_LAND)
    _aim(bpy.data.objects["Earthlight"], tuple(way * 100.0), (0.0, 0.0, 0.0))


# ---------------------------------------------------------------- his breath on the glass

FOG = (0.0, -0.91, -0.42)                    # the middle of the fog on the visor, from the middle of the bubble: under his mouth, at the foot of the glass
FOG_R = 0.426                                # just inside the glass
FOG_FLAT = 1.9                               # it spreads this much further along the glass than up it


def _fog(stage, helmet):
    """A film of fog on the inside of the visor, under his mouth: a patch of the bubble's own
    curve that is white where it has grown and clear elsewhere, with a ragged edge, spread wider
    than it is high, as breath spreads on cold glass. Its material's "Reach" says how far it has
    spread from FOG, and "Thick" how dense it is."""
    import bpy
    from kit.stage import colour
    rings, round_ = 12, 28
    a = np.linspace(math.radians(-55.0), math.radians(55.0), round_)
    e = np.linspace(math.radians(-44.0), math.radians(-4.0), rings)
    ways = np.array([(math.sin(x) * math.cos(y), -math.cos(x) * math.cos(y), math.sin(y)) for y in e for x in a])
    triangles = []
    for i in range(rings - 1):
        for j in range(round_ - 1):
            k = i * round_ + j
            triangles += [(k, k + 1, k + round_ + 1), (k, k + round_ + 1, k + round_)]
    m = bpy.data.materials.new("visor_fog")
    nodes, link = m.node_tree.nodes, m.node_tree.links.new
    nodes.clear()
    out = nodes.new("ShaderNodeOutputMaterial")
    where = nodes.new("ShaderNodeTexCoord").outputs["Object"]
    off = nodes.new("ShaderNodeVectorMath")
    off.operation = "SUBTRACT"
    link(where, off.inputs[0])
    off.inputs[1].default_value = tuple(FOG_R * props._unit(FOG))
    squashed = nodes.new("ShaderNodeVectorMath")
    squashed.operation = "MULTIPLY"
    link(off.outputs["Vector"], squashed.inputs[0])
    squashed.inputs[1].default_value = (1.0, 1.0, FOG_FLAT)
    far = nodes.new("ShaderNodeVectorMath")
    far.operation = "LENGTH"
    link(squashed.outputs["Vector"], far.inputs[0])
    grain = nodes.new("ShaderNodeTexNoise")
    grain.inputs["Scale"].default_value, grain.inputs["Detail"].default_value = 22.0, 4.0
    link(where, grain.inputs["Vector"])
    ragged = nodes.new("ShaderNodeMath")
    ragged.operation = "MULTIPLY_ADD"
    link(grain.outputs["Fac"], ragged.inputs[0])
    ragged.inputs[1].default_value = 0.07
    link(far.outputs["Value"], ragged.inputs[2])
    reach = nodes.new("ShaderNodeMapRange")
    reach.name = "Reach"
    link(ragged.outputs["Value"], reach.inputs["Value"])
    reach.inputs["To Min"].default_value, reach.inputs["To Max"].default_value = 1.0, 0.0
    thick = nodes.new("ShaderNodeMath")
    thick.name = "Thick"
    thick.operation = "MULTIPLY"
    link(reach.outputs["Result"], thick.inputs[0])
    # Fog on glass is lit from both sides, and scatters what comes through it: half a white
    # that takes the light falling on it, half a white that lets it through.
    lit, through = nodes.new("ShaderNodeBsdfDiffuse"), nodes.new("ShaderNodeBsdfTranslucent")
    lit.inputs["Color"].default_value = colour("#e8f0f4")
    through.inputs["Color"].default_value = colour("#dfeaf2")
    white = nodes.new("ShaderNodeMixShader")
    white.inputs["Fac"].default_value = 0.5
    link(lit.outputs["BSDF"], white.inputs[1])
    link(through.outputs["BSDF"], white.inputs[2])
    clear = nodes.new("ShaderNodeBsdfTransparent")
    mixed = nodes.new("ShaderNodeMixShader")
    link(thick.outputs["Value"], mixed.inputs["Fac"])
    link(clear.outputs["BSDF"], mixed.inputs[1])
    link(white.outputs["Shader"], mixed.inputs[2])
    # It throws no shadow, and the light that bounces about goes through it.
    path = nodes.new("ShaderNodeLightPath")
    skip = nodes.new("ShaderNodeMath")
    skip.operation = "MAXIMUM"
    link(path.outputs["Is Shadow Ray"], skip.inputs[0])
    link(path.outputs["Is Diffuse Ray"], skip.inputs[1])
    final = nodes.new("ShaderNodeMixShader")
    link(skip.outputs["Value"], final.inputs["Fac"])
    link(mixed.outputs["Shader"], final.inputs[1])
    link(nodes.new("ShaderNodeBsdfTransparent").outputs["BSDF"], final.inputs[2])
    link(final.outputs["Shader"], out.inputs["Surface"])
    patch = stage.shape("visor_fog", ways * FOG_R, np.array(triangles), normals=-ways, material=m)
    for how in ("visible_shadow", "visible_diffuse"):
        setattr(patch, how, False)
    return props._hang(patch, helmet["helmet"]), m


def _breath(t):
    """How far the fog has spread (metres across the glass) and how dense it is, at time t: he
    breathes out as the shot begins; it blooms from in front of his mouth and clears from its
    edges back to it, gone by the time he has looked at the Earth for a second."""
    out = fx.smooth(t, 0.0, 0.25)
    gone = fx.smooth(t, 0.30, 0.65)
    return 0.04 + 0.13 * out * (1.0 - 0.75 * gone), 0.6 * out * (1.0 - gone)


# ---------------------------------------------------------------- the glint

# Where the pod's blink comes into his visor from: a small lamp of the pod's gold, 25 m off and
# out of the picture, put in each frame where the camera sees the glass mirror it: at the left
# edge of his visor (so far round to his right and so far up, in the helmet's terms), sliding
# a little in across the glass as the camera comes round. (The look from the camera is traced
# off the visor's bent mirror, as `_mirror` has bent it in that frame.) It is only there for
# the last blink: before that its light would wander over the glass while he looks at the Earth.
GLINT_ON = ((40.0, 12.0), (36.0, 10.0))      # where on the visor it is seen, at frame 82 and at the end: (degrees round to his right, degrees up). Nearer the rim, the glass is seen so edge on that it is lost
GLINT_FAR = 25.0
GLINT_SIZE = 0.8                             # a point of light in the glass, and not a smear across it
GLINT_FROM = 3.40                            # seconds: there from frame 82 on

# The crown's mast stands between him and the low sun, and would lay its shadow across his
# face: here, where no shadow on the ground is seen, it casts none.
UNSHADOWED = ("top_mast", "top_lamp", "top_dish", "top_cabinet", "top_aerial")
# The railing round the crown: its rails ran across the picture behind his chest and paws,
# where the pats are, and it is taken away (as in S13). It is far behind him, and not missed.
RAILING = ("top_posts", "top_rails", "top_gate", "top_chain")

# The dead Moon behind him, soft and dark. The low sun is behind the camera here, and would
# light the plain flat and pale behind his white fur; for this shot it is only DARK as bright
# as the set has it, so that his face, the glass and the seed are what we see.
DARK = 0.18
DARKENED = ("top_steel", "boulder")


def _darken(stage):
    """The plain, the boulders on it and the crown's steel, DARK as bright as the set paints
    them. (The colours they had are kept, so that this can be done again with another DARK.)"""
    import bpy
    from kit.stage import colour
    sockets = stage.kept.get("darkened")
    if sockets is None:
        sockets, ash = [], np.array(colour(world.ASH))
        for node in bpy.data.materials["regolith"].node_tree.nodes:                   # the plain's own colour, times its dust
            for socket in node.inputs:
                if socket.type == "RGBA" and not socket.is_linked and np.allclose(np.array(socket.default_value), ash, atol=1e-4):
                    sockets.append((socket, tuple(socket.default_value)))
        for name in DARKENED:
            socket = bpy.data.materials[name].node_tree.nodes["Principled BSDF"].inputs["Base Color"]
            sockets.append((socket, tuple(socket.default_value)))
        stage.kept["darkened"] = sockets
    for socket, was in sockets:
        socket.default_value = tuple(float(v) * DARK for v in was[:3]) + (1.0,)


def dress(stage):
    import bpy
    helmet = stage.kept["helmet"] = props.helmet(stage)
    stage.kept["capsule"] = props.capsule(stage)
    for key in ("segments", "words", "chin"):                     # the readout, down on the collar's top
        x, y, z = helmet[key].location
        helmet[key].location = (x, y, z - READOUT_DOWN)
    _sky(stage)
    _darken(stage)
    for name, thing in stage.kept["set"]["crown"].items():
        if name and name.startswith(UNSHADOWED) and hasattr(thing, "visible_shadow"):
            thing.visible_shadow = False
        if name and name.startswith(RAILING):
            stage.hide(thing)
    stage.kept["fog"] = _fog(stage, stage.kept["helmet"])
    glint = moon._bead(stage, "glint", (0.0, 0.0, 0.0), GLINT_SIZE, bpy.data.materials["pod_beacon_green"])
    for how in ("visible_shadow", "visible_diffuse", "visible_camera"):
        setattr(glint, how, False)
    stage.kept["glint"] = glint


def _redo(stage):
    _sky(stage)
    _darken(stage)


FOLLOW = 0.35                                # how much of his head's turning the helmet takes: it sits on his shoulders, and his head moves inside it


def _seat(stage, helmet, t):
    """The helmet as props.wear puts it on, but turning only FOLLOW of the way with his head, so
    that his eyes and his head can go down to his tummy and the seed without its collar coming
    down over his chest. Its hose is drawn again to where its collar now is."""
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


def _on_visor(t):
    """Where on the visor the Earth is seen at time t, in the helmet's own terms (-y forward, z
    up, his right towards -x), on the outside of the glass."""
    k = fx.smooth(t, -0.5, FRAMES / 24.0 + 1.0)
    side, up = (math.radians(fx.mix(a, b, k)) for a, b in zip(*EARTH_ON))
    return 0.44 * np.array([-math.sin(side) * math.cos(up), -math.cos(side) * math.cos(up), math.sin(up)])


def _mirror(stage, helmet, t):
    """Bends the visor's mirror so that the camera sees the Earth at `_on_visor(t)`: the glass
    there is turned to face half way between the camera and the Earth, and the rest of it with
    it, flattened BIG times, so that the Earth is seen big there and the black sky round it."""
    props.mirror(stage, helmet, towards=None)
    nodes = helmet["mirror"].node_tree.nodes
    nodes["Mirror"].inputs[1].default_value, nodes["Mirror"].inputs[2].default_value = 1.0 - GLASS, GLASS
    put = props._np(helmet["helmet"].matrix_world)
    there = _on_visor(t)
    at = (put @ np.r_[there, 1.0])[:3]
    facing = props._unit(put[:3, :3] @ there)
    seen = props._unit(np.asarray(stage.eye.matrix_world.translation, float) - at)
    half = props._unit(seen + _way(EARTH_BEARING, EARTH_UP))
    aim = BIG * half - facing
    for i in range(3):
        nodes["Aim"].inputs[i].default_value = float(aim[i])
    nodes["Flat"].outputs[0].default_value = 1.0


def _glint(stage, helmet, t):
    """Puts the glint's lamp where the camera sees the visor mirror it, at GLINT_ON on the glass:
    the look from the camera to that point of the glass, turned off the mirror as `_mirror` has
    bent it in this frame, GLINT_FAR metres on. Call it after `_mirror`."""
    k = fx.smooth(t, GLINT_FROM, FRAMES / 24.0 - GLINT_FROM)
    side, up = (math.radians(fx.mix(a, b, k)) for a, b in zip(*GLINT_ON))
    nodes = helmet["mirror"].node_tree.nodes
    aim = np.array([nodes["Aim"].inputs[i].default_value for i in range(3)])
    flat = nodes["Flat"].outputs[0].default_value
    put = props._np(helmet["helmet"].matrix_world)
    way = np.array([-math.sin(side) * math.cos(up), -math.cos(side) * math.cos(up), math.sin(up)])
    there = (put @ np.r_[0.44 * way, 1.0])[:3]
    facing = props._unit(props._unit(put[:3, :3] @ way) + flat * aim)
    seen = props._unit(np.asarray(stage.eye.matrix_world.translation, float) - there)
    off = 2.0 * float(facing @ seen) * facing - seen
    stage.kept["glint"].location = tuple(there + GLINT_FAR * off)


def _hug(stage, capsule, t=None):
    """The capsule held to his chest by his far paw: where carry(how="chest") would have it if
    both paws were on it, held HELD_AT up its glass, kept there by his body whatever his near
    paw is doing. Each pat nudges it a few millimetres away from the paw, and it comes back:
    the pat has landed."""
    body = props._np(stage.socket("body"))
    nudge = 0.0 if t is None else 0.007 * sum(mf.kick(t, at, 14.0) for at in LANDS)
    put = body @ props._moved(-nudge, -0.341, 0.5 - 0.3874) @ props._moved(0.0, 0.0, -HELD_AT)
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
    stage.hide(stage.kept["glint"], t < GLINT_FROM)
    _seat(stage, helmet, t)
    props.visor(stage, helmet, k=1.0, text="O2 100")
    _mirror(stage, helmet, t)
    _glint(stage, helmet, t)
    reach, thick = _breath(t)
    fog, m = stage.kept["fog"]
    stage.hide(fog, thick <= 0.005)
    nodes = m.node_tree.nodes
    nodes["Reach"].inputs["From Min"].default_value, nodes["Reach"].inputs["From Max"].default_value = reach - 0.02, reach + 0.02
    nodes["Thick"].inputs[1].default_value = thick
    _hug(stage, capsule, t)
    props.frost(stage, capsule, k=0.0)
    props.readout(stage, capsule, k=1.0)
    # The seed glows a little more than it does indoors, so that its green lies on his chest and
    # paws; and it glows up as each pat lands, and dies back.
    pats = sum(mf.kick(t, at, 6.0) for at in LANDS)
    props.glow(stage, capsule, k=GLOW + 1.0 * pats)
    stage.lit(capsule["light"], props.LAMP * (GLOW + PAT_LAMP * pats))
