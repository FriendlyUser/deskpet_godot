"""His breath clears the frost from the capsule's glass: the seed, asleep for 5,000 years, and his face on the glass over it.

S06. The insert, composed as S01 (wake) is. There, his face fills the left of the picture under
the pod's frosted lid, the readout is at the lower right and the pod's cyan strip runs along the
bottom; here, the seed fills the place his face had, about as big, under the capsule's frosted
glass, the big readout is at the lower right, YEARS ASLEEP 5,000, in the pod's lettering, and a
cyan strip runs along the bottom. The same lens, locked off, and no depth of field, as S01 has
none.

The frost melts back from the middle in the 12 frames the pod's lid took, its edge glinting wet
as it goes, as the pod's did, and his breath rolls down the glass and spills round it. Then the
seed holds: plump and round on its cradle, its skin mottled, lit gold from the lantern's side and
shaded on the other, glowing softly from its core; its shoot curled over on top, with its node
ring, uncurling a little as it holds; the strip pulsing slowly, as if breathing; its glow
swelling with each beat of his heart in the sound (f15 and f45). The capsule is held, and
breathes with him: it lifts a few millimetres on each beat and settles. As the frost goes, his
face comes on the glass, faintly, as the glass mirrors it: his pale fur, and his dark eye patches
either side of the seed's top. A gold glint of the lantern slides on the glass.

Cheats, as a cinema cheats. Pao is not on the stage: the camera is where his chest would be,
looking up a little at the capsule held where S05 left it, as a close-up of a thing in someone's
paws is shot. The seed is this shot's own (`_seed`): the capsule's, made to be seen small in S05
and S07, is up close a flat green drop with a dark rim, so here it is hidden, and a bigger, rounder
one, with its own shoot and cradle, stands in the jar in its place. The strip along the bottom is
the capsule's cyan run round the top of its collar, where the glass stands in it (`_band`): the
strip round its foot is under the picture this close. His face on the glass is painted there: a
jar this thin mirrors a face as a narrow sliver. The glint is a card off to the camera's side that
only the glass sees. The big readout is props.years, brought close to the camera, as S01 brought
the pod's.
"""
import math

import numpy as np

from kit import fx
from kit.panda import mf

from .. import props, world
from ..sets import loft
from . import capsule as s05

FRAMES = 60
SET = "loft"
CUES = {"breath": 0.000, "clear": 0.500, "heart": 0.625}
STILLS = (0.0, 0.25, 0.5, 0.7, 1.5, 2.4)

SINCE = 3.75                        # how long the set-up has run as this shot begins: S05

# Where the capsule is: up under his chin, as S05 leaves it, upright and turned as he is.
HELD = s05.own(0.0, s05.UP_AT[1] + s05.STEP, s05.UP_AT[2] - props.GRIP)    # he has stepped back from the table with it

# The camera, in the capsule's own terms (its foot at 0, +z up, +y towards Pao): as high as the
# top of its collar, so that the cyan band there (`BAND`) is seen edge on, as a straight line;
# 0.37 m off, looking up 10.4 degrees, so that the line runs along the bottom of the picture as the
# pod's strip does in S01; and turned 7 degrees to our right, so that the seed fills the left of
# the picture where his face was, and the lower right is left to the readout.
EYE = (0.0, 0.37, 0.0635)
AIM = (-0.0443, 0.0088, 0.1304)
LENS = 50.0                         # S01's
WIDE, HIGH = 960, 540               # the picture's shape, in the units the face on the glass is laid out in (a draft's pixels)

# The big readout: where its case is in the picture, as the pod's is in S01 (from the left and
# from the top, as parts of the picture's width and height), and how far off it is brought: nearer
# than the glass.
READOUT = ((0.52, 0.985), (0.37, 0.98))
READOUT_OFF = 0.2

# The seed, for this insert alone: about as big in the picture as his face was in S01 (a third of
# its width), plump and round, a little flattened, its point up. Its width, its height and how high
# its foot stands in the jar; how deep it is, for its width; and its outline, from its foot to its
# point (how far up, as a part of its height, and how far out, as a part of half its width).
SEED = (0.085, 0.1, 0.082)
DEEP = 0.86
OUTLINE = ((0.0, 0.0), (0.025, 0.42), (0.08, 0.72), (0.17, 0.92), (0.3, 1.0), (0.44, 0.98), (0.57, 0.91),
           (0.69, 0.79), (0.79, 0.63), (0.87, 0.45), (0.93, 0.28), (0.97, 0.14), (0.99, 0.05), (1.0, 0.0))
LEAN = 5.0                          # it leans so many degrees to our left, as a living thing is never quite upright
SEAM = (65.0, 0.0022)               # its seam, a shallow groove from its foot over its point: how far round from our left it runs (90 faces us), and how wide
SKIN = ("#4ea853", "#2f7a34", "#1f5525")    # its skin: its green, the darker green it is mottled with, and the fine flecks in it
MOTTLE = (38.0, 210.0)              # how many patches of the mottle to a metre, and of the flecks
GLOW = 0.38                         # how strongly it glows from its core (it fades to nothing at its edge)
BEAT = 0.25                         # and how much more at each beat of his heart
KEY = ((0.2, 0.3, 0.33), 3.0)       # the gold that lights it alone, from the top left of the picture (the lantern's side): from where, and how strong (watts)
LAMP = 0.6                          # how much of its own light the capsule's lamp in it gives, of props.LAMP: it lit the frost green
# Its shoot: how thick its stem is, how tall; how wide its curl starts, how tight it ends and how
# many turns it makes; and how many degrees it uncurls over the hold. It is a fresher, paler
# green than the seed (SHOOT_GREEN), and its node ring a bulge of the same green, a little darker.
SPROUT = (0.0026, 0.015, 0.0066, 0.0018, 1.25, 30.0)
NODE_AT = 0.5                       # its node ring, so far up the stem
SHOOT_GREEN = ("#86d06f", "#5fae52", 0.35)  # the shoot's green, its node's, and how much it glows
PRONGS = (30.0, 150.0, 270.0)       # where the cradle's three prongs are, round from our left (90 faces us): one either side at the front, one behind
# The cyan band round the top of the collar: how far out, and from how high to how high.
BAND = (0.0748, 0.0625, 0.0645)

MELTS = 0.5                         # the frost goes from the middle in 12 frames, as the pod's did
FROST = (0.55, 0.3)                 # how much is left round the edges then (as in S01), and at the end
ICE = ("#e8f3ff", 0.35, "#c9d6e2")  # the frost's own light, blue-white, and how much (lit only by the seed in it, it was grey-green grime); and what it lets through
THAW = 0.6                          # how brightly its edge glints wet as it goes
# It is crystals, as the pod's frost in S01, not a cloud: veins like the fronds of a fern at two
# sizes (so many to a metre, as many to the picture as the pod's), how thin they are (in the
# noise's measure), over a layer thinner between them (from, to) that they thicken by so much;
# its edge ragged finely (so many to a metre, by so much), and crisp: less wide than props makes
# it (in its measure of how far it has grown).
CRYSTAL = (22.0, 65.0, 0.08, (0.55, 0.8), 0.5)
RAGGED = (150.0, 0.12)
EDGE = 0.012
STRIP = (0.75, 1.25, 2.4)           # the strip's pulse: dimmest, brightest, and how long a breath takes
EVERY = 1.25                        # his heart beats every 30 frames, as the score has it (score.py: "his heart, slow")
BOB = (0.0025, 0.0005)              # how far the capsule lifts on each beat, as his chest does, and how far it drifts (metres)
GHOST = (0.0, 0.4)                  # how much light his face gives back from the glass, at its palest: frosted (frost mirrors nothing), and clear
FACE = (0.3, 0.6)                   # when it begins to show, and how long it takes: from f7 to f22, once the middle is clear
GLINT = 24.0                        # how bright the lantern's gold is, in the glass: gold, not white


def _at(name):
    return CUES[name]


def heart(t, first):
    """How much the seed's glow swells with his heart, as the sound beats it (sounds.heart: two
    soft knocks, the second weaker, 0.26 s after the first), from `first` every EVERY seconds:
    1 just after the first knock, 0 between beats."""
    out = 0.0
    for beat in range(max(0, math.floor((t - first) / EVERY) - 1), math.floor((t - first) / EVERY) + 1):
        at = first + beat * EVERY
        out += mf.bump(t, at - 0.04, 0.2) + 0.7 * mf.bump(t, at + 0.22, 0.2)
    return out


def _bob(t):
    """How far the capsule is from where he holds it, in its own terms: it lifts a little on each
    beat of his heart and settles, as a thing held to a breathing chest does, and drifts a little."""
    rise, drift = BOB
    first = _at("heart")
    lift = sum(mf.bump(t, first + k * EVERY - 0.05, 0.95) for k in range(2))
    return np.array([drift * math.sin(2 * math.pi * t / 2.3 + 0.4), 0.0,
                     rise * lift + drift * math.sin(2 * math.pi * t / 2.9 + 1.1)])


def _place(t=None):
    """The capsule's place in the set (4 x 4): where he holds it, and at `t`, as it breathes."""
    held = np.asarray(HELD, float)
    if t is not None:
        held = held + props._turn(0.0, 0.0, s05.HEADING)[:3, :3] @ _bob(t)
    return props._moved(*held) @ props._turn(0.0, 0.0, s05.HEADING)


def _in_set(p, t=None):
    """A place in the capsule's own terms, in the set: where it is held, or at `t`, as it breathes."""
    return (_place(t) @ np.r_[np.asarray(p, float), 1.0])[:3]


def act(t):
    return None


def camera(t):
    # Still: the capsule breathes in the picture, the camera does not.
    return dict(at=tuple(_in_set(EYE)), look=tuple(_in_set(AIM)), lens=LENS)


def _basis():
    """The camera's right, ahead and up, in the set; and where it is."""
    cam = camera(0.0)
    at = np.array(cam["at"])
    ahead = props._unit(np.array(cam["look"]) - at)
    right = props._unit(np.cross(ahead, (0.0, 0.0, 1.0)))
    return right, ahead, np.cross(right, ahead), at


def _seen(p):
    """Where a place in the capsule's own terms (as it is held, still) falls in the picture: x from
    the left and y from the top, in WIDE x HIGH units."""
    eye, aim = np.asarray(EYE, float), np.asarray(AIM, float)
    ahead = props._unit(aim - eye)
    right = props._unit(np.cross(ahead, (0.0, 0.0, 1.0)))
    up = np.cross(right, ahead)
    v = np.asarray(p, float) - eye
    f = WIDE * LENS / 36.0
    d = v @ ahead
    return np.array([WIDE / 2 + f * (v @ right) / d, HIGH / 2 - f * (v @ up) / d])


# ---------------------------------------------------------------- the seed

def _outline(n=72):
    """The seed's outline, from its foot to its point: n places (how far out, how high), in
    metres, evenly along it. A smooth curve through OUTLINE, mirrored over the middle line at each
    end, so that it meets the middle line square: round at its foot, and a soft point at its top."""
    w, h, _ = SEED
    pts = np.array([(r * w / 2, s * h) for s, r in OUTLINE])
    ext = np.vstack([pts[1] * (-1.0, 1.0), pts, pts[-2] * (-1.0, 1.0)])
    dense = []
    for i in range(1, len(ext) - 2):
        p0, p1, p2, p3 = ext[i - 1], ext[i], ext[i + 1], ext[i + 2]
        for u in np.linspace(0.0, 1.0, 24, endpoint=False):
            dense.append(0.5 * (2 * p1 + (p2 - p0) * u + (2 * p0 - 5 * p1 + 4 * p2 - p3) * u * u + (3 * p1 - p0 - 3 * p2 + p3) * u ** 3))
    dense.append(pts[-1])
    dense = np.array(dense)
    dense[:, 0] = np.maximum(dense[:, 0], 0.0)
    far = np.r_[0.0, np.cumsum(np.linalg.norm(np.diff(dense, axis=0), axis=1))]
    along = np.linspace(0.0, far[-1], n)
    return np.stack([np.interp(along, far, dense[:, 0]), np.interp(along, far, dense[:, 1])], axis=1)


def _lean(points):
    """Places on the seed, upright, as it stands: leaning LEAN degrees to our left (+x), about its foot."""
    foot = np.array([0.0, 0.0, SEED[2]])
    a = math.radians(LEAN)
    turn = np.array([[math.cos(a), 0.0, math.sin(a)], [0.0, 1.0, 0.0], [-math.sin(a), 0.0, math.cos(a)]])
    return (np.asarray(points, float) - foot) @ turn.T + foot


def _seed_shape(around=96):
    """The seed, as corners and triangles in the capsule's own terms: its outline turned about its
    middle line, a little flattened front to back, and leaning (`_lean`); and, for each corner, how
    far it is round its skin from the line of its seam (metres, + towards us: "seam")."""
    _, _, foot = SEED
    line = _outline()
    a = np.linspace(0.0, 2 * math.pi, around, endpoint=False)
    off = (a - math.radians(SEAM[0]) + math.pi) % (2 * math.pi) - math.pi
    rings = line[1:-1]
    corners, seam = [(0.0, 0.0, foot + line[0][1])], [0.0]
    for r, z in rings:
        corners += [(r * math.cos(b), DEEP * r * math.sin(b), foot + z) for b in a]
        seam += list(r * off)
    corners.append((0.0, 0.0, foot + line[-1][1]))
    seam.append(0.0)
    corners = _lean(corners)
    top = len(corners) - 1
    tris = [(0, 1 + (i + 1) % around, 1 + i) for i in range(around)]
    for j in range(len(rings) - 1):
        for i in range(around):
            p, q = 1 + j * around + i, 1 + j * around + (i + 1) % around
            tris += [(p, q, q + around), (p, q + around, p + around)]
    last = 1 + (len(rings) - 1) * around
    tris += [(last + i, last + (i + 1) % around, top) for i in range(around)]
    middle = _lean([(0.0, 0.0, foot + 0.45 * SEED[1])])[0]
    return corners, props._outwards(corners, tris, middle), np.array(seam)


def _skin():
    """The seed's skin: a green mottled with a darker green and finely flecked, a little glossy;
    and lit from within, with a glow that is strongest where we look straight into it and fades to
    nothing at its edge, darker where the mottle is, so that it is seen round, with a lit side and
    a shaded side, and alive, not as a flat green shape with a dark rim. The glow is a node named
    "Glow" (stage.glows works on it)."""
    import bpy
    from kit.stage import colour
    m = bpy.data.materials.new("SeedInsertSkin")
    tree = m.node_tree
    tree.nodes.clear()
    new, link = tree.nodes.new, tree.links.new
    where = new("ShaderNodeTexCoord").outputs["Object"]

    def noise(scale, detail):
        node = new("ShaderNodeTexNoise")
        node.inputs["Scale"].default_value, node.inputs["Detail"].default_value, node.inputs["Roughness"].default_value = scale, detail, 0.55
        link(where, node.inputs["Vector"])
        return node.outputs["Fac"]

    def ramp(value, lo, hi, out=(0.0, 1.0)):
        node = new("ShaderNodeMapRange")
        node.interpolation_type = "SMOOTHSTEP"
        node.inputs["From Min"].default_value, node.inputs["From Max"].default_value = lo, hi
        node.inputs["To Min"].default_value, node.inputs["To Max"].default_value = out
        link(value, node.inputs["Value"])
        return node.outputs["Result"]

    def mix(k, a, b):
        node = new("ShaderNodeMix")
        node.data_type = "RGBA"
        link(k, node.inputs["Factor"])
        for socket, c in ((node.inputs["A"], a), (node.inputs["B"], b)):
            if isinstance(c, str):
                socket.default_value = colour(c)
            else:
                link(c, socket)
        return node.outputs["Result"]

    green, dark, fleck = SKIN
    patches = ramp(noise(MOTTLE[0], 4.0), 0.4, 0.62)
    flecks = ramp(noise(MOTTLE[1], 2.0), 0.63, 0.69)
    # Its seam: a shallow groove, darker, from its foot over its point (the corners carry how far
    # they are from it: see _seed_shape).
    off = new("ShaderNodeAttribute")
    off.attribute_name = "seam"
    away = new("ShaderNodeMath")
    away.operation = "ABSOLUTE"
    link(off.outputs["Fac"], away.inputs[0])
    groove = ramp(away.outputs[0], 0.0, SEAM[1], (1.0, 0.0))
    bsdf = new("ShaderNodeBsdfPrincipled")
    link(mix(groove, mix(flecks, mix(patches, green, dark), fleck), dark), bsdf.inputs["Base Color"])
    bsdf.inputs["Roughness"].default_value = 0.55
    bsdf.inputs["Coat Weight"].default_value = 0.1
    bsdf.inputs["Coat Roughness"].default_value = 0.3
    dent = new("ShaderNodeBump")
    dent.invert = True
    dent.inputs["Strength"].default_value = 0.6
    dent.inputs["Distance"].default_value = 0.0015
    link(groove, dent.inputs["Height"])
    link(dent.outputs["Normal"], bsdf.inputs["Normal"])
    edge = new("ShaderNodeLayerWeight")
    edge.inputs["Blend"].default_value = 0.5
    core = ramp(edge.outputs["Facing"], 0.0, 0.7, (1.0, 0.0))
    deep = new("ShaderNodeMath")
    deep.operation = "MULTIPLY_ADD"
    deep.inputs[1].default_value, deep.inputs[2].default_value = -0.45, 1.0
    link(patches, deep.inputs[0])
    seamed = new("ShaderNodeMath")
    seamed.operation = "MULTIPLY_ADD"
    seamed.inputs[1].default_value, seamed.inputs[2].default_value = -0.5, 1.0
    link(groove, seamed.inputs[0])
    much = new("ShaderNodeMath")
    much.operation = "MULTIPLY"
    link(core, much.inputs[0])
    link(deep.outputs[0], much.inputs[1])
    more = new("ShaderNodeMath")
    more.operation = "MULTIPLY"
    link(much.outputs[0], more.inputs[0])
    link(seamed.outputs[0], more.inputs[1])
    much = more
    glow = new("ShaderNodeEmission")
    glow.name = "Glow"
    glow.inputs["Color"].default_value = colour(world.GREEN)
    glow.inputs["Strength"].default_value = GLOW
    tint = new("ShaderNodeMix")
    tint.data_type, tint.blend_type = "RGBA", "MULTIPLY"
    tint.inputs["Factor"].default_value = 1.0
    tint.inputs["A"].default_value = colour(world.GREEN)
    link(much.outputs[0], tint.inputs["B"])
    link(tint.outputs["Result"], glow.inputs["Color"])
    both = new("ShaderNodeAddShader")
    link(bsdf.outputs["BSDF"], both.inputs[0])
    link(glow.outputs["Emission"], both.inputs[1])
    link(both.outputs["Shader"], new("ShaderNodeOutputMaterial").inputs["Surface"])
    m.cycles.emission_sampling = "NONE"                    # the capsule's lamp in it gives its light: the skin is only seen
    return m


def _cradle(stage, capsule):
    """Three dark prongs, rising from the capsule's little pedestal and closing round the foot of
    this seed, as the capsule's own close round its own (PRONGS: one either side at the front, one
    behind)."""
    w, h, foot = SEED
    line = _outline()
    touch = 0.13 * h
    r = float(np.interp(touch, line[:, 1], line[:, 0]))
    material = props._material(capsule["capsule_cradle"])
    out = []
    for k, round_ in enumerate(PRONGS):
        a = math.radians(round_)
        c, s = math.cos(a), math.sin(a)
        reach = r / math.sqrt(c * c + (s / DEEP) ** 2) + 0.0016      # the seed is flattened: how far its skin is, that way
        path = props._bezier(np.array([0.034, 0.0, 0.0722]), np.array([0.047, 0.0, 0.08]),
                             np.array([reach + 0.007, 0.0, foot + touch - 0.008]), np.array([reach, 0.0, foot + touch]), 14)
        path = np.c_[path[:, 0] * c, path[:, 0] * s, path[:, 2]]
        # It holds the seed where it leans: its tip goes with the seed's skin.
        path[-5:] = path[-5:] + np.linspace(0.0, 1.0, 5)[:, None] * (_lean(path[-1:])[0] - path[-1])
        corners, tris = props._tube(path, 0.0022, 8)
        thing = stage.shape("SeedCradle%d" % k, corners, tris, material=material)
        out.append(props._hang(thing, capsule["capsule"]))
    return out


def _swollen(points, r):
    """A round tube through some places, as thick at each as `r` says."""
    points = np.asarray(points, float)
    corners, tris = props._tube(points, 1.0, 10)
    corners = (points[:, None, :] + (corners.reshape(len(points), 10, 3) - points[:, None, :]) * np.asarray(r)[:, None, None]).reshape(-1, 3)
    return corners, tris


def _shoot(t):
    """The seed's shoot, as three shapes (corners and triangles each) in the capsule's own terms: a
    stem from its point, a node where the stem swells a little, and a curl at its top that turns
    over towards our left; it leans with the seed, and uncurls a little as the shot holds."""
    _, h, foot = SEED
    thick, tall, r0, r1, turns, opens = SPROUT
    tip = foot + h - 0.0015
    top = tip + tall
    stem = props._bezier(np.array([0.0, 0.0, tip]), np.array([-0.0015, 0.0, tip + 0.4 * tall]),
                         np.array([0.002, 0.0, tip + 0.75 * tall]), np.array([0.001, 0.0, top]), 24)
    end = 2 * math.pi * turns - math.radians(opens) * fx.smooth(t, _at("clear"), FRAMES / 24.0 - _at("clear"))
    a = np.linspace(0.0, end, 44)
    r = r0 * (r1 / r0) ** (a / (2 * math.pi * turns))
    middle = np.array([0.001 + r0, 0.0, top])
    curl = middle + np.stack([-r * np.cos(a), np.zeros_like(a), r * np.sin(a)], axis=1)
    # The node: the stem swells there, to a little more than its own thickness, and back.
    u = np.linspace(-1.0, 1.0, 13)
    k = NODE_AT * (len(stem) - 1)
    places = np.array([np.interp(k + 2.2 * v, np.arange(len(stem)), stem[:, i]) for v in u for i in range(3)]).reshape(-1, 3)
    swell = thick * (0.96 + 0.42 * np.cos(0.5 * math.pi * u) ** 2)
    stem, curl, places = _lean(stem), _lean(curl), _lean(places)
    return (props._tapered(stem, thick, thick * 0.85), props._tapered(curl, thick * 0.85, 0.0009),
            _swollen(places, swell))


def _seed(stage, capsule):
    """This shot's seed in the capsule (see the cheats above), with its shoot, its cradle and a
    small gold light of its own, all hung from the capsule; the capsule's own seed, its seam, its
    shoot and its cradle are hidden (`_own_hidden`). Gives what the shot moves: the skin, and the
    shoot's three shapes."""
    import bpy
    skin = _skin()
    green, darker, glows = SHOOT_GREEN
    fresh = stage.paint("SeedInsertShoot", green, rough=0.5, glow=green, glows=glows)
    node = stage.paint("SeedInsertNode", darker, rough=0.5, glow=darker, glows=glows)
    for material in (fresh, node):
        material.cycles.emission_sampling = "NONE"
    corners, tris, seam = _seed_shape()
    body = stage.shape("SeedInsert", corners, tris, material=skin, more={"seam": seam})
    shoot = [stage.shape(name, *shape, material=material) for name, shape, material in
             zip(("SeedInsertStem", "SeedInsertCurl", "SeedInsertNode"), _shoot(0.0), (fresh, fresh, node))]
    for thing in [body] + shoot:
        thing.visible_shadow = False                   # the capsule's lamp is inside it
        props._hang(thing, capsule["capsule"])
    _cradle(stage, capsule)
    # The gold from the top left, on the seed and its shoot alone.
    at, strength = KEY
    middle = (0.0, 0.0, SEED[2] + 0.45 * SEED[1])
    key = stage.spot(at=tuple(_in_set(at)), look=tuple(_in_set(middle)), strength=strength, colour=world.GOLD, cone=30.0, edge=0.6, size=0.02, name="SeedKey")
    key.visible_camera = False
    lit = bpy.data.collections.new("SeedKeyLit")
    for thing in [body] + shoot:
        lit.objects.link(thing)
    key.light_linking.receiver_collection = lit
    return dict(skin=skin, shoot=shoot)


def _own_hidden(stage, capsule):
    """The capsule's own seed, its seam and its cradle, out of the picture: this shot has its own
    (stage.hide of the capsule puts back all that hangs from it, so this is done every frame)."""
    for key in ("seed", "seed_seam", "capsule_cradle"):
        stage.hide(capsule[key], True)


def _band(stage, capsule):
    """The cyan band round the top of the collar, along the bottom of the picture: made of the
    stuff of the strip round its foot, so it pulses with it (props.readout)."""
    radius, low, high = BAND
    thing = stage.shape("SeedBand", *props._band(radius, low, high, n=128), material=capsule["readout_glow"])
    thing.visible_shadow = False
    return props._hang(thing, capsule["capsule"])


# ---------------------------------------------------------------- the frost, white

def _ice(stage, capsule):
    """The frost on the capsule's glass, as this shot shows it: white ice with a blue cast, lit a
    little of itself, so that what is left of it round the edges as it melts reads as ice (lit only
    by the seed inside it, it read as grey-green grime); and its edge glints wet as it goes, as the
    pod's did in S01. "Melting" sets how brightly the edge glints; it is seen, and lights nothing."""
    from kit.stage import colour
    m = capsule["glass"]
    tree = m.node_tree
    new, link = tree.nodes.new, tree.links.new
    hue, glows, through = ICE
    white = next(n for n in tree.nodes if n.bl_idname == "ShaderNodeBsdfPrincipled")
    white.inputs["Emission Color"].default_value = colour(hue)
    white.inputs["Emission Strength"].default_value = glows
    next(n for n in tree.nodes if n.bl_idname == "ShaderNodeBsdfTranslucent").inputs["Color"].default_value = colour(through)
    out = next(n for n in tree.nodes if n.bl_idname == "ShaderNodeOutputMaterial")
    was = out.inputs["Surface"].links[0].from_socket

    def maths(how, a, b):
        node = new("ShaderNodeMath")
        node.operation = how
        for socket, x in zip(node.inputs, (a, b)):
            if isinstance(x, float):
                socket.default_value = x
            else:
                link(x, socket)
        return node.outputs[0]
    cover = tree.nodes["Grown"].outputs["Result"]          # 0 melted, 1 frost, and between on its edge
    edge = maths("POWER", maths("MULTIPLY", maths("MULTIPLY", cover, maths("SUBTRACT", 1.0, cover)), 4.0), 2.0)
    melting = new("ShaderNodeValue")
    melting.name = "Melting"
    glint = new("ShaderNodeEmission")
    glint.inputs["Color"].default_value = (0.85, 0.95, 1.0, 1.0)
    link(maths("MULTIPLY", maths("MULTIPLY", edge, melting.outputs[0]), new("ShaderNodeLightPath").outputs["Is Camera Ray"]), glint.inputs["Strength"])
    both = new("ShaderNodeAddShader")
    link(was, both.inputs[0])
    link(glint.outputs["Emission"], both.inputs[1])
    link(both.outputs["Shader"], out.inputs["Surface"])
    m.cycles.emission_sampling = "NONE"                    # the glass's own light is only seen
    # Crystals, not a cloud (CRYSTAL): how thick the frost is where it has grown, instead of
    # props' fine crust; and its edge ragged finely (RAGGED). tick makes the edge crisp (EDGE).
    where = new("ShaderNodeTexCoord").outputs["Object"]

    def noise(scale, detail):
        node = new("ShaderNodeTexNoise")
        node.inputs["Scale"].default_value, node.inputs["Detail"].default_value = scale, detail
        node.inputs["Roughness"].default_value = 0.6
        link(where, node.inputs["Vector"])
        return node.outputs["Fac"]

    def ramp(x, low, high, to_low=0.0, to_high=1.0):
        node = new("ShaderNodeMapRange")
        node.inputs["From Min"].default_value, node.inputs["From Max"].default_value = low, high
        node.inputs["To Min"].default_value, node.inputs["To Max"].default_value = to_low, to_high
        link(x, node.inputs["Value"])
        return node.outputs["Result"]

    big, small, thin, (low, high), more = CRYSTAL

    def veins(scale, detail):
        off = maths("ABSOLUTE", maths("SUBTRACT", maths("MULTIPLY", noise(scale, detail), 2.0), 1.0), 0.0)
        return ramp(off, thin, 0.0)                         # 1 where the noise crosses its middle, 0 a little off it
    ridge = maths("MAXIMUM", veins(big, 3.0), maths("MULTIPLY", veins(small, 2.0), 0.75))
    between = ramp(noise(0.4 * big, 1.0), 0.3, 0.7, low, high)
    crystal = maths("MINIMUM", maths("ADD", maths("MULTIPLY", ridge, more), between), 1.0)
    thick = next(l.to_node for l in tree.links if l.from_node.name == "Grown" and l.to_node.bl_idname == "ShaderNodeMath"
                 and l.to_node.operation == "MULTIPLY" and l.to_node.inputs[1].links
                 and l.to_node.inputs[1].links[0].from_node.bl_idname == "ShaderNodeMapRange")
    link(crystal, thick.inputs[1])
    grown = tree.nodes["Grown"]
    scale, much = RAGGED
    link(maths("ADD", grown.inputs["Value"].links[0].from_socket, maths("MULTIPLY", maths("SUBTRACT", noise(scale, 2.0), 0.5), much)), grown.inputs["Value"])


# ---------------------------------------------------------------- his face on the glass

# His face on the glass, as it lies in the picture (in WIDE x HIGH units, from the top left): the
# middle of his head, and its half-width and half-height; one eye patch (the other is mirrored
# about the head's middle), up either side of the seed's top where the glass shows the dark room,
# its half-width, half-height and tilt; his muzzle, low over the seed; and how much of it shows
# over the seed itself: a reflection adds light, and over the seed it only washed it out.
HEAD = ((318.0, 225.0), (245.0, 240.0))
PATCH = ((172.0, 128.0), (50.0, 70.0), 24.0)
MUZZLE = ((318.0, 330.0), (115.0, 85.0))
OVER = 0.12


def _over_seed(x, y, soft=14.0):
    """How much a place in the picture (WIDE x HIGH units) is over the seed: 1 inside its outline
    as the camera sees it, 0 outside, soft between."""
    _, _, foot = SEED
    line = _outline()
    left = np.array([_seen((r, 0.0, foot + z)) for r, z in line])[::-1]
    right = np.array([_seen((-r, 0.0, foot + z)) for r, z in line])[::-1]
    top, bottom = left[0, 1], left[-1, 1]
    xl = np.interp(y, left[:, 1], left[:, 0])
    xr = np.interp(y, right[:, 1], right[:, 0])
    across = np.minimum(x - xl, xr - x)
    down = np.minimum(y - top, bottom - y)
    return np.clip(np.minimum(across, down) / soft + 0.5, 0.0, 1.0)


def _face(wide=320, high=180):
    """His face as the glass mirrors it, laid out in the picture: a pale round face, darker where
    his eye patches are, palest on his muzzle; soft, as a reflection on a curved glass is; and
    faint over the seed. A wide x high picture of the whole frame, as colour and how much of it
    shows (rows from the bottom up, as Blender has them)."""
    row, col = np.mgrid[0:high, 0:wide]
    x = (col + 0.5) / wide * WIDE
    y = (1.0 - (row + 0.5) / high) * HIGH

    def inside(middle, size, tilt=0.0, edge=0.12):
        a = math.radians(tilt)
        u = (x - middle[0]) * math.cos(a) + (y - middle[1]) * math.sin(a)
        v = -(x - middle[0]) * math.sin(a) + (y - middle[1]) * math.cos(a)
        far = np.sqrt((u / size[0]) ** 2 + (v / size[1]) ** 2)
        return np.clip((1.0 - far) / edge + 0.5, 0.0, 1.0)

    (mx, my), size, tilt = PATCH
    other = (2 * HEAD[0][0] - mx, my)
    head = inside(*HEAD)
    patches = np.maximum(inside((mx, my), size, -tilt), inside(other, size, tilt))
    muzzle = inside(*MUZZLE)
    shows = head * (1.0 - patches) * (0.55 + 0.45 * muzzle) * (1.0 - (1.0 - OVER) * _over_seed(x, y))
    kernel = np.exp(-0.5 * (np.arange(-8, 9) / 3.0) ** 2)
    kernel /= kernel.sum()
    for axis in (0, 1):
        shows = np.apply_along_axis(lambda line: np.convolve(line, kernel, mode="same"), axis, shows)
    out = np.empty((high, wide, 4), np.float32)
    out[..., :3] = (0.95, 0.9, 0.82)
    out[..., 3] = shows
    return out


def _ghost(stage, capsule):
    """His face on the glass: a thin skin just outside the glass, round the side that faces the
    camera, that shows `_face` faintly, to the camera alone, each point of it where it falls in the
    picture. It hangs from the capsule."""
    import bpy
    n, m = 49, 30
    a = np.radians(np.linspace(8.0, 172.0, n))             # round the side that faces the camera (+y)
    z = np.linspace(BAND[2], 0.25, m)
    top = 0.272 - props.RG                                # where the glass's dome begins
    r = np.where(z <= top, props.RG, np.sqrt(np.maximum(props.RG ** 2 - (z - top) ** 2, 1e-6))) + 0.0006
    corners = np.array([[r[j] * math.cos(a[i]), r[j] * math.sin(a[i]), z[j]] for j in range(m) for i in range(n)])
    uv = np.array([_seen(p) for p in corners]) / (WIDE, HIGH)
    uv[:, 1] = 1.0 - uv[:, 1]
    tris = []
    for j in range(m - 1):
        for i in range(n - 1):
            p, q = j * n + i, j * n + i + 1
            tris += [(p, q, q + n), (p, q + n, p + n)]
    tris = props._outwards(corners, tris, np.array([0.0, 0.0, 0.15]))
    face = _face()
    picture = bpy.data.images.new("SeedGhost", face.shape[1], face.shape[0], alpha=True)
    picture.pixels.foreach_set(face.ravel())
    picture.pack()
    mat = bpy.data.materials.new("SeedGhost")
    tree = mat.node_tree
    tree.nodes.clear()
    new, link = tree.nodes.new, tree.links.new
    texture = new("ShaderNodeTexImage")
    texture.image = picture
    texture.extension = "CLIP"
    link(new("ShaderNodeTexCoord").outputs["UV"], texture.inputs["Vector"])
    # A reflection adds light and takes none away: the glass lets everything through, and his
    # face's light is added to it. So it shows over the dark beyond the glass, and hardly over
    # the bright seed; his dark eye patches are where nothing is added.
    much = new("ShaderNodeMath")
    much.operation = "MULTIPLY"
    much.name = "Ghost"
    much.inputs[1].default_value = GHOST[0]
    link(texture.outputs["Alpha"], much.inputs[0])
    seen = new("ShaderNodeMath")
    seen.operation = "MULTIPLY"
    link(much.outputs[0], seen.inputs[0])
    link(new("ShaderNodeLightPath").outputs["Is Camera Ray"], seen.inputs[1])
    shine = new("ShaderNodeEmission")
    link(texture.outputs["Color"], shine.inputs["Color"])
    link(seen.outputs[0], shine.inputs["Strength"])
    both = new("ShaderNodeAddShader")
    link(new("ShaderNodeBsdfTransparent").outputs["BSDF"], both.inputs[0])
    link(shine.outputs["Emission"], both.inputs[1])
    link(both.outputs["Shader"], new("ShaderNodeOutputMaterial").inputs["Surface"])
    mat.cycles.emission_sampling = "NONE"
    skin = stage.shape("SeedGhost", corners, tris, material=mat)
    loops = np.array(tris).ravel()
    layer = skin.data.uv_layers.get("UVMap") or skin.data.uv_layers.new(name="UVMap")
    layer.data.foreach_set("uv", uv[loops].astype(np.float32).ravel())
    for way in ("visible_shadow", "visible_diffuse", "visible_glossy", "visible_transmission"):
        setattr(skin, way, False)
    return props._hang(skin, capsule["capsule"])


# ---------------------------------------------------------------- the lantern's glint

def _glint(stage, t):
    """A tall card of gold light off to the camera's side and above it, that only the glass
    sees: its glint on the glass is a thin upright line, which slides across the glass as the
    card swings round the capsule (the lantern still rocking from the climb)."""
    near = np.array([0.0, props.RG, 0.15])
    view = near - np.array(EYE)
    out = view * np.array([1.0, -1.0, 1.0])               # the look, mirrored by the glass where it faces us
    # Round to the left of the glass, clear of his face's eye patch.
    round_ = math.radians(-105.0 + 16.0 * fx.smooth(t, 0.0, 2.5) + 1.5 * s05.swing(t + SINCE))
    turn = np.array([[math.cos(round_), -math.sin(round_), 0.0], [math.sin(round_), math.cos(round_), 0.0], [0.0, 0.0, 1.0]])
    middle = near + turn @ (props._unit(out) * 0.6)          # near: the wall of the loft is just behind the camera
    face = props._unit(near - middle)
    across = props._unit(np.cross(face, (0.0, 0.0, 1.0)))
    up = np.cross(across, face)
    corners = [middle + across * sx * 0.05 + up * sy * 0.3 for sx, sy in ((-1, -1), (1, -1), (1, 1), (-1, 1))]
    corners = np.array([_in_set(c, t) for c in corners])
    stage.shape("SeedGlint", corners, props._outwards(corners, [(0, 1, 2), (0, 2, 3)], _in_set(near, t)))


# ---------------------------------------------------------------- his breath, rolling down the glass

def _breath(stage, t, n=14, seed=6):
    """His breath, from over the camera: soft puffs of the room's mist that come down from the
    top of the picture, roll down the near side of the glass and spill round its sides, thinning
    out, as the frost goes. On the frost they are white on white: it is where they spill past
    the glass, against the dark, that they are seen. Nothing after."""
    u = t - _at("breath")
    if u < 0.0 or u > 1.0:
        loft._nothing(stage, "SeedBreath")
        return
    rng = np.random.default_rng(seed)
    born = rng.uniform(-0.15, 0.25, n)
    age = u - born
    alive = (age >= 0.0) & (age < 0.75)
    if not alive.any():
        loft._nothing(stage, "SeedBreath")
        return
    # Born just inside the top of the picture (it looks up, and they are nearer than the glass).
    start = np.c_[rng.uniform(-0.09, 0.09, n), rng.uniform(0.07, 0.12, n), rng.uniform(0.16, 0.23, n)]
    way = np.c_[1.2 * start[:, 0] + rng.normal(0.0, 0.02, n), rng.uniform(-0.04, 0.0, n), rng.uniform(-0.3, -0.22, n)]
    slows = (1.0 - np.exp(-2.5 * age)) / 2.5
    at = np.array([_in_set(p, t) for p in start + way * slows[:, None]])
    way = np.array([_in_set(w) - _in_set((0.0, 0.0, 0.0)) for w in way])
    size = 0.025 + 0.05 * np.sqrt(np.clip(age, 0.0, None))
    thick = 0.45 * np.clip(age / 0.1, 0.0, 1.0) * np.clip(1.0 - age / 0.75, 0.0, 1.0) ** 1.5
    right, _, up, _ = _basis()
    at, way, size, thick = at[alive], way[alive], size[alive], thick[alive]
    flat = np.stack([way @ right, way @ up], axis=1)
    flat /= np.maximum(np.linalg.norm(flat, axis=1, keepdims=True), 1e-6)
    along = flat[:, :1] * right + flat[:, 1:] * up
    across = -flat[:, 1:] * right + flat[:, :1] * up
    corner = np.array([[-1, -1], [1, -1], [1, 1], [-1, 1]], float)
    places = at[:, None, :] + size[:, None, None] * (corner[None, :, :1] * along[:, None, :] * 1.6 + corner[None, :, 1:] * across[:, None, :])
    k = len(at)
    tris = (np.arange(k)[:, None, None] * 4 + np.array([[0, 1, 2], [0, 2, 3]])[None]).reshape(-1, 3)
    stage.shape("SeedBreath", places.reshape(-1, 3), tris, more={"mist_u": np.tile(corner[:, 0], k), "mist_v": np.tile(corner[:, 1], k), "mist_k": np.repeat(thick, 4)})


# ---------------------------------------------------------------- the stage

def _bring_readout(stage, capsule):
    """The big readout, brought close to the lower right of the picture, square on to the
    camera, as S01 brought the pod's. It stays there as the capsule breathes."""
    case = props.years(stage, capsule)
    right, ahead, up, at = _basis()
    wide = READOUT_OFF * 36.0 / LENS
    high = wide * 9.0 / 16.0
    (x0, x1), (y0, _) = READOUT
    sw, sh = props.YEARS_SCREEN[0] / 2, props.YEARS_SCREEN[1] / 2
    rim = props.YEARS_CASE[0]
    size = (x1 - x0) * wide / (2 * (sw + rim))
    corner = at + ahead * READOUT_OFF + right * (x0 - 0.5) * wide + up * (0.5 - y0) * high
    middle = corner + right * size * (sw + rim) - up * size * (sh + rim)
    put = np.eye(4)
    put[:3, 0], put[:3, 1], put[:3, 2], put[:3, 3] = right * size, ahead * size, up * size, middle
    case.parent = None
    case.matrix_world = props._matrix(put)


def dress(stage):
    kept = stage.kept["set"]
    capsule = kept["capsule"]
    loft.capsule(stage, False)
    capsule["capsule"].matrix_world = props._matrix(_place(0.0))
    stage.hide(capsule["capsule"], False)
    stage.kept["seed"] = _seed(stage, capsule)
    _own_hidden(stage, capsule)
    _band(stage, capsule)
    _ice(stage, capsule)
    _bring_readout(stage, capsule)
    stage.kept["ghost"] = _ghost(stage, capsule)
    glint = stage.shape("SeedGlint", np.zeros((3, 3)), np.array([[0, 1, 2]]), material=stage.glow("SeedGlint", world.GOLD, GLINT, lights=False))
    for way in ("visible_camera", "visible_shadow", "visible_diffuse", "visible_transmission"):
        setattr(glint, way, False)
    breath = stage.shape("SeedBreath", np.zeros((3, 3)) + [0.0, 0.0, -60.0], np.array([[0, 1, 2]]), material=kept["mist"])
    breath.visible_shadow = False


def tick(stage, t):
    kept = stage.kept["set"]
    capsule = kept["capsule"]
    seed = stage.kept["seed"]
    tau = t + SINCE
    # The room as S05 leaves it: the lantern rocking still, the pane cracked and quiet.
    s05.lantern(stage, 1.0, s05.swing(tau))
    loft.alarm(stage, -1.0)
    loft.crack(stage, 0.3)
    loft.burst(stage, -1.0)
    loft.iris(stage, 0.0)
    loft.vent(stage, -1.0)
    loft.locker(stage, 0.0)
    loft.helmet(stage, True)
    loft.dust(stage, tau)
    loft.capsule(stage, False)
    # The capsule, held, breathing with him; this shot's seed in it.
    capsule["capsule"].matrix_world = props._matrix(_place(t))
    stage.hide(capsule["capsule"], False)
    _own_hidden(stage, capsule)
    for thing, shape in zip(seed["shoot"], _shoot(t)):
        stage.shape(thing.name, *shape)
    # The frost melts back from the middle of what we see, in 12 frames, his breath rolling down,
    # its edge glinting wet as it goes.
    near = _in_set((0.0, 0.3, SEED[2] + 0.45 * SEED[1]), t)
    melted = fx.smooth(t, _at("breath"), MELTS)
    left, last = FROST
    k = 1.0 - (1.0 - left) * melted - (left - last) * fx.smooth(t, MELTS, FRAMES / 24.0 - MELTS)
    props.frost(stage, capsule, k=k, at=near)
    grown = capsule["glass"].node_tree.nodes["Grown"]
    middle = 0.5 * (grown.inputs["From Min"].default_value + grown.inputs["From Max"].default_value)
    grown.inputs["From Min"].default_value, grown.inputs["From Max"].default_value = middle - EDGE, middle + EDGE
    capsule["glass"].node_tree.nodes["Melting"].outputs[0].default_value = THAW * fx.smooth(t, 0.02, 0.06) * (1.0 - fx.smooth(t, MELTS - 0.04, 0.5))
    _breath(stage, t)
    # His face on the glass: not there on the frost, coming once the middle is clear.
    comes = fx.smooth(t, *FACE)
    stage.kept["ghost"].active_material.node_tree.nodes["Ghost"].inputs[1].default_value = GHOST[0] + (GHOST[1] - GHOST[0]) * comes
    # The strip and the readouts breathe; the seed's glow beats with the heart.
    low, high, takes = STRIP
    breathes = low + (high - low) * (0.5 - 0.5 * math.cos(2 * math.pi * t / takes))
    props.readout(stage, capsule, k=breathes)
    props.years(stage, capsule, k=1.0)
    beat = heart(t, _at("heart"))
    stage.glows(seed["skin"], GLOW + BEAT * beat)
    stage.lit(capsule["light"], props.LAMP * LAMP * (1.0 + 0.3 * beat))
    _glint(stage, t)
