"""The vault: the cryo bunker under the dome's valley, where Pao has slept for 5,000 years. The
film opens here.

A concrete and steel room, 16 x 12 x 4.5 m (vault.forma): its floor is z = 0, its middle is the
origin, and the camera's side is -y. Seven pods stand in it (props/cryopod.forma): Pao's at the
head of the aisle by the near wall, the only one alight, and six dead ones in two columns either
side of the aisle, iced over, two of them open and empty. At the far end (+y) a rusted ramp goes
up to the blast door (props/door.forma, turned to face the room), and beyond the door there is
only light.

    power(stage, k)                 the pod's strips, its readout and their light: 1 working, 0 dead
    readout(stage, big, small="")   what the pod's screen says
    frost(stage, k)                 frost on the inside of Pao's lid: 1 frozen white, 0 clear
    lid(stage, open_)               Pao's lid: 0 shut, 1 fully open
    vapour(stage, t)                the cold breath that spills out, t seconds after the lid starts to open
    door(stage, open_)              the blast door: 0 shut (the room is dark), 1 wide open, and the light through it
    dust(stage, t)                  dust hanging in the air, wandering
    lamp(stage, k)                  the amber emergency lamp: 1 as it is, 0 out

A shot calls them from its tick, every frame. Each sets what it changes from its arguments alone.
"""
import math

import numpy as np

from kit import acting, fx, sets
from kit.panda import mf

from .. import world

HX, HY, HZ = 8.0, 6.0, 4.5                 # half as wide, half as deep, and how high the room is (as in vault.forma)
SILL, LAND, RUN = 1.0, 1.0, 3.2            # the doorway's sill, and the ramp up to it: its landing and its slope
PX = 3.4                                    # the columns of dead pods, either side of the aisle

# Pao's pod, and the measurements of the pod that a shot needs (as in cryopod.forma).
POD = (0.0, -3.0)                           # its middle, on the floor
BED = 0.40                                  # the top of its mattress
HINGE = (0.0, 1.07, 0.70)                   # its lid's hinge, from the pod's middle
OPEN = 58.0                                 # how far the lid turns up when it is fully open, in degrees: a canopy, raised
SCREEN = (1.19, 0.40, 1.04)                 # the middle of the readout's screen, from the pod's middle
TILT, TURN = -12.0, 20.0                    # the screen is tipped back this much, and turned this much to our right

# The dead pods: where each stands, how it is turned, and how far its lid is open (0 shut).
DEAD = [((-PX, -3.0), 1.5, 0.0), ((PX, -3.0), -1.0, 0.0), ((-PX, 0.0), 0.5, 32.0),
        ((PX, 0.0), 2.0, 0.0), ((-PX, 3.0), -1.5, 0.0), ((PX, 3.0), 1.0, 58.0)]

DOOR_AT = (0.0, HY + 1.0, 0.0)              # where door.forma's own middle goes: its wall's face is then the outside of ours
DOOR_OPEN = 105.0                           # how far the door swings when it is wide open, in degrees
SHUT = 0.002                                # as far open as the door may be and still let no light in
SUN = (-0.32, 1.0, 0.62)                    # the way the light comes in through the door from: outside, up, a little from our left
SUNLIGHT = "#efe3cc"                        # world.SUNLIGHT, greyed: the light of the valley, through the haze of the dome
AMBIENT = 400.0                             # the faint cold light from above that lets the dead pods be seen, in watts
AMBER = 40.0                                # and the emergency lamp's, enough to pool on the door's wall and the ramp

# Where things are, and where Pao goes. Each is dict(at=(x, y, z), heading=degrees); a heading of 0
# faces the camera's side (-y), 180 faces the door.
PLACES = {
    "pod": dict(at=(POD[0], POD[1] - 0.07, BED), heading=0.0),            # lying in his pod, on his back, head towards the door: dict(tip=-90, pivot=120, ...)
    "sit": dict(at=(POD[0], POD[1] + 0.1, BED), heading=0.0),             # sat up in his pod, facing the foot of it: acting.clip("sit")
    "floor": dict(at=(POD[0] - 1.2, POD[1] + 0.3, 0.0), heading=180.0),   # stood on the floor at the left of his pod, turned to the door
    "aisle": dict(at=(0.0, 0.0, 0.0), heading=180.0),                      # half way up the aisle between the dead pods
    "ramp_foot": dict(at=(0.0, HY - LAND - RUN - 0.45, 0.0), heading=180.0),   # at the foot of the ramp, facing up it
    "landing": dict(at=(0.0, HY - 0.5, SILL), heading=180.0),             # at the top of the ramp, before the door
    "door": dict(at=(0.0, HY + 0.6, SILL), heading=180.0),                # on the sill, in the doorway, close enough to push the door
    "readout": dict(at=(POD[0] + SCREEN[0], POD[1] + SCREEN[1], SCREEN[2]), heading=TURN),    # the middle of the pod's screen, and the way it faces
    "lamp": dict(at=(2.55, HY - 0.13, 3.25), heading=0.0),                # the amber emergency lamp, on the far wall
    "roots": dict(at=(-6.8, 4.6, HZ), heading=0.0),                       # where the dead roots broke through the ceiling
}


def _lying(**more):
    """Pao asleep on his back in his pod."""
    return dict(tip=-90.0, pivot=120.0, eyes=mf.lids(1.0, 0.0), **dict(PLACES["pod"], **more))


def _local(point, pod=POD):
    """A place given from the pod's middle, in the room."""
    return (pod[0] + point[0], pod[1] + point[1], point[2])


def _screen(x, z, ahead=0.027):
    """A place on the face of the pod's screen, in the pod's own measurements: x across it, z up
    it, from its middle, and `ahead` in front of it."""
    a, b = math.radians(TILT), math.radians(TURN)
    y, z = -ahead * math.cos(a) - z * math.sin(a), -ahead * math.sin(a) + z * math.cos(a)
    return (x * math.cos(b) - y * math.sin(b) + SCREEN[0], x * math.sin(b) + y * math.cos(b) + SCREEN[1], z + SCREEN[2])


def _unseen(light, glints=True):
    """A light that lights the set, but is not itself seen by the camera (nor, unless it
    `glints`, in the glass)."""
    light.visible_camera = False
    light.visible_glossy = glints
    light.visible_transmission = False
    return light


def _rime(stage, name, face, hue=(0.74, 0.86, 0.95), shows=0.0, middle=(0.0, -1.07, 0.0)):
    """Frost for the inside of a lid: crystals of ice, white where they have grown and nothing
    where they have not. It grows from the edge of the lid inwards, last over the sleeper's face
    (`face`, a place in the lid's own measurements), with a ragged edge: see `frost`. It lies in
    veins like the fronds of a fern, with points in it that glint when the pod is alight. Seen
    through the near side of the lid it is a veil, thinner by `shows`, and on the far side dense
    and lit, so that even frozen over the sleeper shows against it (`middle`: the middle of the
    lid, in its own measurements); over the top it stays dense. The kit has no such material,
    so it is made here from Blender's nodes."""
    import bpy
    m = bpy.data.materials.get(name) or bpy.data.materials.new(name)
    tree = m.node_tree
    tree.nodes.clear()
    new, link = tree.nodes.new, tree.links.new

    def maths(how, a, b=0.0, c=0.0):
        node = new("ShaderNodeMath")
        node.operation = how
        for socket, x in zip(node.inputs, (a, b, c)):
            if isinstance(x, float):
                socket.default_value = x
            else:
                link(x, socket)
        return node.outputs[0]

    def ramp(x, low, high, to_low=0.0, to_high=1.0, label=None):
        node = new("ShaderNodeMapRange")
        if label:
            node.name = label
        node.inputs["From Min"].default_value, node.inputs["From Max"].default_value = low, high
        node.inputs["To Min"].default_value, node.inputs["To Max"].default_value = to_low, to_high
        link(x, node.inputs["Value"])
        return node.outputs["Result"]

    def noise(at, scale, detail, rough=0.5):
        node = new("ShaderNodeTexNoise")
        node.inputs["Scale"].default_value, node.inputs["Detail"].default_value, node.inputs["Roughness"].default_value = scale, detail, rough
        link(at, node.inputs["Vector"])
        return node

    where = new("ShaderNodeTexCoord").outputs["Object"]
    # Where it has grown: late near the face and in the noise's high places, early far from it, with a ragged edge. `frost` moves the edge.
    far = new("ShaderNodeVectorMath")
    far.operation = "DISTANCE"
    far.inputs[1].default_value = face
    link(where, far.inputs[0])
    grown = maths("MULTIPLY_ADD", noise(where, 6.0, 3.0, 0.65).outputs["Fac"], 0.7, maths("MULTIPLY", far.outputs["Value"], 0.9))
    grown = maths("MULTIPLY_ADD", noise(where, 38.0, 2.0).outputs["Fac"], 0.14, grown)
    cover = ramp(grown, 0.0, 1.0, label="Grown")
    # The crystals: veins like the fronds of a fern, where two noises cross their middles (at two sizes), over a
    # layer that is thicker in some places than in others.
    def veins(scale, detail, sharp):
        off = maths("ABSOLUTE", maths("MULTIPLY_ADD", noise(where, scale, detail, 0.6).outputs["Fac"], 2.0, -1.0))
        return maths("POWER", maths("SUBTRACT", 1.0, off), sharp)
    ridge = maths("MAXIMUM", veins(7.0, 3.0, 6.0), maths("MULTIPLY", veins(23.0, 2.0, 5.0), 0.75))
    crystal = maths("MINIMUM", maths("MULTIPLY_ADD", ridge, 0.4, ramp(noise(where, 2.5, 1.0).outputs["Fac"], 0.3, 0.7, 0.6, 0.85)), 1.0)
    # Seen from outside, the frost on the near side of the lid is a veil, thinner by `shows`, and that on the far side,
    # which faces us, is dense and lit: so whoever lies there is a shadow against it, the dark of his ears and arms.
    # Which side is which: the face of the shell that faces away from the middle of the lid is its outside.
    out_ = new("ShaderNodeVectorMath")
    out_.operation = "SUBTRACT"
    out_.inputs[1].default_value = middle
    link(where, out_.inputs[0])
    normal = new("ShaderNodeTexCoord").outputs["Normal"]
    facing = new("ShaderNodeVectorMath")
    facing.operation = "DOT_PRODUCT"
    link(out_.outputs["Vector"], facing.inputs[0])
    link(normal, facing.inputs[1])
    # Only on the sides of the lid: over the top of it the frost stays dense, round the clearing over his face.
    upright = new("ShaderNodeSeparateXYZ")
    link(normal, upright.inputs["Vector"])
    thin = maths("SUBTRACT", 1.0, maths("MULTIPLY", ramp(upright.outputs["Z"], 0.85, 0.45), shows))
    veil = new("ShaderNodeMapRange")
    veil.inputs["From Min"].default_value, veil.inputs["From Max"].default_value, veil.inputs["To Min"].default_value = -0.01, 0.01, 1.0
    link(facing.outputs["Value"], veil.inputs["Value"])
    link(thin, veil.inputs["To Max"])
    veil = veil.outputs["Result"]
    # The frost is a thin shell, and a look through a wall of it crosses two faces: only the one that looks at us is frost.
    side = new("ShaderNodeNewGeometry")
    thick = maths("MULTIPLY", maths("MULTIPLY", cover, crystal), maths("MULTIPLY", veil, maths("SUBTRACT", 1.0, side.outputs["Backfacing"])))
    white = new("ShaderNodeBsdfPrincipled")
    white.inputs["Base Color"].default_value = (*hue, 1.0)
    white.inputs["Roughness"].default_value = 0.4
    white.inputs["Sheen Weight"].default_value = 0.3
    bump = new("ShaderNodeBump")                     # the ridges stand out, and catch the light
    bump.inputs["Strength"].default_value = 0.35
    link(ridge, bump.inputs["Height"])
    link(bump.outputs["Normal"], white.inputs["Normal"])
    through = new("ShaderNodeBsdfTranslucent")       # frost lets light through it: lit from inside, the lid glows
    through.inputs["Color"].default_value = (0.55, 0.78, 0.92, 1.0)
    both = new("ShaderNodeMixShader")
    both.inputs["Factor"].default_value = 0.45
    link(white.outputs["BSDF"], both.inputs[1])
    link(through.outputs["BSDF"], both.inputs[2])
    # It glows with the strips' light, as frost on a lit window does (`power` sets how much), and points of it glint.
    points = new("ShaderNodeTexVoronoi")
    points.inputs["Scale"].default_value = 150.0
    link(where, points.inputs["Vector"])
    glint = maths("MULTIPLY", ramp(points.outputs["Distance"], 0.12, 0.04), ramp(_red(new, link, points.outputs["Color"]), 0.72, 0.8))
    hue_ = new("ShaderNodeMix")
    hue_.data_type = "RGBA"
    hue_.inputs["A"].default_value = (0.5, 0.88, 1.0, 1.0)
    hue_.inputs["B"].default_value = (14.0, 16.0, 16.0, 1.0)
    link(glint, hue_.inputs["Factor"])
    shine = new("ShaderNodeEmission")
    shine.name = "Glow"
    shine.inputs["Strength"].default_value = 0.0
    link(hue_.outputs["Result"], shine.inputs["Color"])
    seen = new("ShaderNodeMixShader")              # it is seen, but lights nothing: it would light him from all round, and noisily
    link(new("ShaderNodeLightPath").outputs["Is Diffuse Ray"], seen.inputs["Factor"])
    link(shine.outputs["Emission"], seen.inputs[1])
    dark_ = new("ShaderNodeBsdfTransparent")
    dark_.inputs["Color"].default_value = (0.0, 0.0, 0.0, 1.0)
    link(dark_.outputs["BSDF"], seen.inputs[2])
    lit = new("ShaderNodeAddShader")
    link(both.outputs["Shader"], lit.inputs[0])
    link(seen.outputs["Shader"], lit.inputs[1])
    mix = new("ShaderNodeMixShader")
    link(thick, mix.inputs["Factor"])
    link(new("ShaderNodeBsdfTransparent").outputs["BSDF"], mix.inputs[1])
    link(lit.outputs["Shader"], mix.inputs[2])
    link(mix.outputs["Shader"], new("ShaderNodeOutputMaterial").inputs["Surface"])
    _grow(m, 1.0)
    return m


def _red(new, link, colour):
    """The red of a colour, as a number: a Voronoi cell's random colour, made a random number."""
    parts = new("ShaderNodeSeparateColor")
    link(colour, parts.inputs["Color"])
    return parts.outputs["Red"]


def _hoar(stage, name, wide=1.55, long_=2.0):
    """Frost on the floor round a pod: thickest under it, thinning outwards to a ragged edge that
    fades into the concrete, about `wide` and `long_` from the pod's middle, and thin in patches
    all over. Made from Blender's nodes, as `_rime` is."""
    import bpy
    m = bpy.data.materials.get(name) or bpy.data.materials.new(name)
    tree = m.node_tree
    tree.nodes.clear()
    new, link = tree.nodes.new, tree.links.new
    out = new("ShaderNodeOutputMaterial")
    where = new("ShaderNodeTexCoord")
    squash = new("ShaderNodeVectorMath")
    squash.operation = "MULTIPLY"
    squash.inputs[1].default_value = (1.0 / wide, 1.0 / long_, 0.0)
    far = new("ShaderNodeVectorMath")
    far.operation = "LENGTH"
    patches = new("ShaderNodeTexNoise")
    patches.inputs["Scale"].default_value = 2.2
    patches.inputs["Detail"].default_value = 9.0
    patches.inputs["Roughness"].default_value = 0.7
    ragged = new("ShaderNodeMath")
    ragged.operation = "MULTIPLY_ADD"
    ragged.inputs[1].default_value = 0.8
    edge = new("ShaderNodeMapRange")
    edge.inputs["From Min"].default_value, edge.inputs["From Max"].default_value = 1.45, 1.0
    grain = new("ShaderNodeTexNoise")
    grain.inputs["Scale"].default_value = 90.0
    grain.inputs["Detail"].default_value = 2.0
    bump = new("ShaderNodeBump")
    bump.inputs["Strength"].default_value = 0.5
    white = new("ShaderNodeBsdfPrincipled")
    white.inputs["Base Color"].default_value = (0.70, 0.82, 0.92, 1.0)
    white.inputs["Roughness"].default_value = 0.35
    clear = new("ShaderNodeBsdfTransparent")
    mix = new("ShaderNodeMixShader")
    # Thinner in places, so that the concrete shows through: an even sheet of it was a rug.
    thin = new("ShaderNodeTexNoise")
    thin.inputs["Scale"].default_value, thin.inputs["Detail"].default_value = 4.5, 4.0
    link(where.outputs["Object"], thin.inputs["Vector"])
    thinned = new("ShaderNodeMapRange")
    thinned.inputs["From Min"].default_value, thinned.inputs["From Max"].default_value = 0.38, 0.62
    thinned.inputs["To Min"].default_value = 0.3
    link(thin.outputs["Fac"], thinned.inputs["Value"])
    both = new("ShaderNodeMath")
    both.operation = "MULTIPLY"
    link(thinned.outputs["Result"], both.inputs[1])
    link(where.outputs["Object"], squash.inputs[0])
    link(squash.outputs["Vector"], far.inputs[0])
    link(where.outputs["Object"], patches.inputs["Vector"])
    link(where.outputs["Object"], grain.inputs["Vector"])
    link(patches.outputs["Fac"], ragged.inputs[0])
    link(far.outputs["Value"], ragged.inputs[2])
    link(ragged.outputs["Value"], edge.inputs["Value"])
    link(grain.outputs["Fac"], bump.inputs["Height"])
    link(bump.outputs["Normal"], white.inputs["Normal"])
    link(edge.outputs["Result"], both.inputs[0])
    link(both.outputs["Value"], mix.inputs["Factor"])
    link(clear.outputs["BSDF"], mix.inputs[1])
    link(white.outputs["BSDF"], mix.inputs[2])
    link(mix.outputs["Shader"], out.inputs["Surface"])
    return m


def _crust(stage, name, low=1.08):
    """Ice crusted over a dead pod's lid: thick over the top, and running down its sides in
    tongues to a ragged edge, about `low` above the floor; greyer where it is thin. Made from
    Blender's nodes, as `_rime` is."""
    import bpy
    from kit.stage import colour
    m = bpy.data.materials.get(name) or bpy.data.materials.new(name)
    tree = m.node_tree
    tree.nodes.clear()
    new, link = tree.nodes.new, tree.links.new

    def noise(at, scale, detail):
        node = new("ShaderNodeTexNoise")
        node.inputs["Scale"].default_value, node.inputs["Detail"].default_value = scale, detail
        link(at, node.inputs["Vector"])
        return node.outputs["Fac"]

    def maths(how, a, b):
        node = new("ShaderNodeMath")
        node.operation = how
        for socket, x in zip(node.inputs, (a, b)):
            if isinstance(x, (int, float)):
                socket.default_value = x
            else:
                link(x, socket)
        return node.outputs[0]

    where = new("ShaderNodeTexCoord").outputs["Object"]
    drawn = new("ShaderNodeMapping")                     # a noise drawn out up and down: the edge runs down in tongues
    drawn.inputs["Scale"].default_value = (6.0, 6.0, 0.8)
    link(where, drawn.inputs["Vector"])
    parts = new("ShaderNodeSeparateXYZ")
    link(where, parts.inputs["Vector"])
    patches = noise(where, 3.0, 5.0)
    height = maths("ADD", parts.outputs["Z"], maths("ADD", maths("MULTIPLY", noise(drawn.outputs[0], 1.0, 3.0), 0.36),
                                                         maths("MULTIPLY", patches, 0.12)))
    cover = new("ShaderNodeMapRange")
    cover.inputs["From Min"].default_value, cover.inputs["From Max"].default_value = low + 0.22, low + 0.27
    link(height, cover.inputs["Value"])
    hue = new("ShaderNodeMix")                           # greyer where it is thin
    hue.data_type = "RGBA"
    hue.inputs["A"].default_value, hue.inputs["B"].default_value = colour("#6f7d89"), colour("#b6c4d0")
    link(maths("MULTIPLY", patches, 1.4), hue.inputs["Factor"])
    ice = new("ShaderNodeBsdfPrincipled")
    link(hue.outputs["Result"], ice.inputs["Base Color"])
    ice.inputs["Roughness"].default_value = 0.55
    bump = new("ShaderNodeBump")
    bump.inputs["Strength"].default_value = 0.4
    link(noise(where, 40.0, 3.0), bump.inputs["Height"])
    link(bump.outputs["Normal"], ice.inputs["Normal"])
    mix = new("ShaderNodeMixShader")
    link(cover.outputs["Result"], mix.inputs["Factor"])
    link(new("ShaderNodeBsdfTransparent").outputs["BSDF"], mix.inputs[1])
    link(ice.outputs["BSDF"], mix.inputs[2])
    link(mix.outputs["Shader"], new("ShaderNodeOutputMaterial").inputs["Surface"])
    return m


def _grow(material, k):
    """How much of a lid a frost material covers: 1 all of it, 0 none."""
    edge = material.node_tree.nodes["Grown"]
    at = (1.0 - k) * 2.6 + 0.02
    edge.inputs["From Min"].default_value, edge.inputs["From Max"].default_value = at - 0.05, at + 0.05


def _soft_glass(material, misted=0.22, mirrors=0.45):
    """Makes the kit's thin glass a little misted, so that what it mirrors is soft (the strips would
    be wires of light in it), and less of a mirror where it is seen at a slant: a curved lid seen
    from the side would otherwise mirror the dark room, and hide whoever lies under it."""
    tree = material.node_tree
    next(n for n in tree.nodes if n.type == "BSDF_GLOSSY").inputs["Roughness"].default_value = misted
    mix = next(n for n in tree.nodes if n.type == "MIX_SHADER")
    old = mix.inputs["Factor"].links[0].from_socket
    less = tree.nodes.new("ShaderNodeMath")
    less.operation = "MULTIPLY"
    less.inputs[1].default_value = mirrors
    tree.links.new(old, less.inputs[0])
    tree.links.new(less.outputs["Value"], mix.inputs["Factor"])
    return material


def _by_name(brought):
    """What bring gave, by the names the parts have in the .forma file (a second copy of a file
    comes with its names ending .001)."""
    return {name.split(".")[0]: part for name, part in brought.items()}


def _twin(stage, pod, at, turn):
    """One more pod like `pod` (by name, as `_by_name` gives it), sharing its meshes and its
    materials: it costs little."""
    root = stage.copy(pod[""], at=at, turn=turn)
    out = {"": root}
    for name, part in pod.items():
        if name and part.parent is pod[""]:
            twin = stage.copy(part)
            twin.parent = root
            out[name] = twin
    return out


def build(stage):
    import bpy
    room = stage.bring(sets.made("pao/sets/vault.forma"), name="vault")
    pod = _by_name(stage.bring(sets.made("pao/props/cryopod.forma"), name="pod", at=(POD[0], POD[1], 0.0)))
    dead = _by_name(stage.bring(sets.made("pao/props/cryopod.forma"), name="dead"))
    blast = stage.bring(sets.made("pao/props/door.forma"), name="door", at=DOOR_AT, turn=180.0)

    # ---- the room: concrete stained by five thousand years of damp, steel gone to rust, dust on everything
    stage.paint("vault_concrete", world.CONCRETE, rough=0.95)
    stage.mottle("vault_concrete", "#4d4b45", scale=0.7, detail=6, bump=0.15, sharp=0.35)
    stage.paint("vault_floor", "#5d5e5a", rough=0.9)
    stage.mottle("vault_floor", "#7c796f", scale=1.3, detail=5, bump=0.08, sharp=0.4)
    stage.paint("vault_steel", world.STEEL, rough=0.55, metal=0.7)
    stage.mottle("vault_steel", world.RUST, scale=1.8, detail=5, sharp=0.65, rough=0.9)
    stage.paint("vault_dark", "#1d1f23", rough=0.6, metal=0.5)
    stage.paint("vault_rust", world.RUST, rough=0.85, metal=0.3)
    stage.mottle("vault_rust", "#3e2416", scale=3.0, detail=6, bump=0.25, sharp=0.5)
    stage.paint("vault_root", world.BARK, rough=0.95)
    # The water that came in with the roots froze on them: streaks of rime on the bark, which is all
    # that the faint light finds of them in that far corner (bare, they were not seen at all).
    stage.mottle("vault_root", "#9db0c0", scale=4.0, detail=5, bump=0.4, stretch=(1.0, 1.0, 4.0), sharp=0.6, rough=0.6)
    stage.paint("vault_soil", "#221c17", rough=1.0)
    stage.paint("vault_ice", "#cfe4f2", rough=0.06)
    stage.paint("vault_lamp_dead", "#5c6066", rough=0.5)
    stage.dress(room["vault_amber"], stage.glow("vault_amber", "#ffa03c", 6.0, lights=False))
    stage.paint("door_steel", world.STEEL, rough=0.5, metal=0.75)
    stage.mottle("door_steel", world.RUST, scale=1.2, detail=6, bump=0.2, sharp=0.6, rough=0.9)
    stage.paint("door_dark", "#202226", rough=0.6, metal=0.5)

    # ---- the door: set in the far wall, its back to the room. What door.forma has outside (its
    # own wall, the sign and lamp over it, its ramp down to the valley) is not seen from here.
    for name, part in blast.items():
        if name and name not in ("blast_door", "door_frame", "bunker"):
            stage.hide(part)
    leaf = blast["blast_door"]
    leaf.rotation_mode = "XYZ"
    # Beyond it there is only light: a pale plane that glows, brightest low down where the haze of
    # the valley is, which nothing sees but the camera (it would put the room in its shadow), and
    # the light itself, from the sun outside. In the air of the room, a blade of it (see `door`).
    outside = stage.shape("vault_outside", [[-12, 0, -4], [12, 0, -4], [12, 0, 12], [-12, 0, 12]], [[0, 1, 2], [0, 2, 3]],
                          material=_haze(stage, "vault_outside"))
    stage.place(outside, at=(0.0, HY + 9.0, 0.0))
    blade = stage.shape("VaultBlade", [[0.0, 0.0, 0.0]] * 3, [[0, 1, 2]], material=_beam(stage, "VaultBlade"))
    for thing in (outside, blade):
        for way in ("visible_diffuse", "visible_glossy", "visible_transmission", "visible_shadow"):
            setattr(thing, way, False)
    sun = stage.sun(at=SUN, strength=0.0, colour=SUNLIGHT, soft=0.4, name="DoorSun")
    spill = _unseen(stage.panel(at=(0.0, HY + 0.4, SILL + 1.6), look=(0.0, 0.0, 0.6), strength=0.0, colour=SUNLIGHT, size=(2.8, 3.0), name="DoorSpill"))

    # ---- Pao's pod, alight
    stage.paint("pod_steel", "#8d96a0", rough=0.45, metal=0.8)
    stage.mottle("pod_steel", world.FROST, scale=2.5, detail=6, sharp=0.55, rough=0.7)
    stage.paint("pod_liner", "#b9c3cb", rough=0.8)
    stage.paint("pod_mattress", "#c9d0d8", rough=0.9)
    stage.paint("pod_ice", "#d8ecf8", rough=0.08)
    stage.paint("pod_frost", world.FROST, rough=0.55)
    for name in ("pod_glass", "pod_glass.001"):
        _soft_glass(bpy.data.materials[name])
    strip = stage.glow("pod_glow", world.CYAN, 6.0, lights=False)
    screen = stage.glow("pod_screen", "#0b5a6c", 0.35, lights=False)
    _hoar(stage, "pod_floor_frost")
    leds = stage.glow("pod_led", world.CYAN, 8.0, lights=False)
    rime = _rime(stage, "pod_rime", (0.0, -0.82, 0.58), shows=0.6)
    text = stage.glow("ReadoutText", "#8ff6ff", 5.0, lights=False)
    for name in ("pod_crust", "pod_snow"):
        stage.hide(pod[name])
    lid_ = pod["pod_lid"]
    lid_.rotation_mode = "XYZ"
    for name, line, z in (("ReadoutBig", 0.075, 0.035), ("ReadoutSmall", 0.034, -0.095)):
        words = stage.words(name, "", at=_screen(0.0, z), size=line, material=text, turn=(90.0 + TILT, 0.0, TURN), font="mono")
        words.parent = pod[""]
    bpy.context.view_layer.update()
    # Its light: down from under the lid on to whoever lies there, a little from the screen's side so
    # that his face has a shape (it rides on the lid, and so lights him from behind and above once
    # the lid is up, a rim on his ears), up from the foot of the rim on to his face, up
    # from the strip inside the rim on to the frost, and out from the strips round its foot on to
    # the floor. (The screen lights nothing: the set has eight lights, and that is enough.)
    within = _unseen(stage.panel(at=_local((0.32, 0.3, 1.18)), look=_local((-0.1, 0.18, 0.75)), strength=0.0, colour="#bdf3ff", size=(0.4, 0.8), name="PodWithin"), glints=False)
    within.parent, within.matrix_parent_inverse = lid_, lid_.matrix_world.inverted()
    rim = _unseen(stage.panel(at=_local((0.0, -0.95, 0.62)), look=_local((0.0, 0.3, 1.35)), strength=0.0, colour=world.CYAN, size=(1.0, 0.12), name="PodRim"), glints=False)
    up = _unseen(stage.panel(at=_local((0.0, 0.0, 0.6)), look=_local((0.0, 0.0, 2.0)), strength=0.0, colour=world.CYAN, size=(1.25, 1.85), name="PodUp"), glints=False)
    pool = _unseen(stage.panel(at=_local((0.0, 0.0, 0.3)), look=_local((0.0, 0.0, 0.0)), strength=0.0, colour=world.CYAN, size=(2.6, 3.2), name="PodPool"), glints=False)
    pod_lights = [(within, 1.2), (rim, 2.0), (up, 4.0), (pool, 18.0)]

    # ---- the dead pods: the same pod, its light gone, iced over; the open ones empty, with snow in them
    stage.paint("pod_steel.001", "#7d858e", rough=0.6, metal=0.7)
    stage.mottle("pod_steel.001", world.FROST, scale=2.0, detail=6, sharp=0.45, rough=0.8)
    stage.paint("pod_liner.001", "#9aa3aa", rough=0.85)
    stage.paint("pod_mattress.001", "#a9b0b7", rough=0.9)
    stage.paint("pod_ice.001", "#d8ecf8", rough=0.1)
    stage.paint("pod_frost.001", "#aebdca", rough=0.7)
    stage.paint("pod_glow.001", "#14242a", rough=0.4, glow="#000000", glows=0.0)
    stage.paint("pod_screen.001", "#05080a", rough=0.15, glow="#000000", glows=0.0)
    stage.paint("pod_led.001", "#0b1114", rough=0.3, glow="#000000", glows=0.0)
    _hoar(stage, "pod_floor_frost.001", wide=1.7, long_=2.2)
    _grow(_rime(stage, "pod_rime.001", (0.0, -0.82, 0.58), hue=(0.42, 0.48, 0.53)), 1.0)
    # The open ones were opened long ago: the frost has gone from their glass, but for its edges.
    # Their lids share one mesh with the shut ones, so they take this frost in place of theirs.
    gone = _rime(stage, "pod_rime_gone", (0.0, -0.82, 0.58), hue=(0.42, 0.48, 0.53))
    _grow(gone, 0.32)
    dead["pod_crust"].material_slots[0].material = _crust(stage, "pod_crust_ice")       # the crust's mesh is shared by them all
    dead_pods = []
    for i, ((x, y), turn, opened) in enumerate(DEAD):
        one = dead if i == 0 else _twin(stage, dead, (x, y, 0.0), turn)
        if i == 0:
            stage.place(dead[""], at=(x, y, 0.0), turn=turn)
        lid_of = one["pod_lid"]
        lid_of.rotation_mode = "XYZ"
        lid_of.rotation_euler = (-math.radians(opened), 0.0, 0.0)
        stage.hide(one["pod_crust"], opened > 0)
        stage.hide(one["pod_snow"], opened <= 0)
        if opened > 0:
            for slot in lid_of.material_slots:
                if slot.material and slot.material.name.startswith("pod_rime"):
                    slot.link, slot.material = "OBJECT", gone
        dead_pods.append(one)

    # ---- light: nearly dark, and cold. A faint light from above, so that the dead pods are
    # shapes; the emergency lamp far off by the door; the pod's own cyan.
    top = stage.panel(at=(0.0, 0.0, 3.85), look=(0.0, 0.0, 0.0), strength=AMBIENT, colour="#8ea7c8", size=(11.0, 9.0), name="Top")
    _unseen(top)
    amber = _unseen(stage.lamp(at=(2.55, HY - 0.45, 3.1), strength=AMBER, colour="#ff9a3c", size=0.12, name="Amber"))
    stage.sky("#000000")
    stage.air("#0b1520", start=3.0, depth=20.0, thick=0.75)
    stage.bloom(0.35, over=0.9, size=0.6)

    kept = dict(room=room, pod=pod, dead=dead_pods, door=blast, leaf=leaf, lid=lid_, strip=strip, screen=screen, leds=leds, text=text,
                rime=rime, pod_lights=pod_lights, sun=sun, spill=spill, outside=outside, blade=blade, amber=amber,
                amber_glow=bpy.data.materials["vault_amber"],
                vapour=stage.paint("Vapour", "#eaf8ff", rough=0.3, glow="#bff2ff", glows=0.4, see=0.8),
                pour=stage.place(_pour(stage, "MistPour"), at=(POD[0], POD[1], 0.0)),
                tub=[stage.place(_layer(stage, "MistTub%d" % i, _stadium(1.98, 1.38), shine=0.5), at=(POD[0], POD[1], z)) for i, z in enumerate(TUB)],
                fog=[stage.place(_layer(stage, "Fog%d" % i, 3.4 * np.stack([np.cos(a), np.sin(a)], axis=1), shine=0.35), at=(POD[0], POD[1], z))
                     for i, z in enumerate(FOG) for a in [np.linspace(0.0, 2 * math.pi, 48, endpoint=False)]],
                dust=stage.paint("VaultDust", "#cfc8b4", rough=1.0))
    stage.kept["set"] = kept
    power(stage, 1.0)
    readout(stage, "4999 Y 364 D", "CRYO 07   POWER 2%")
    frost(stage, 1.0)
    lid(stage, 0.0)
    vapour(stage, -1.0)
    door(stage, 0.0)
    dust(stage, 0.0)
    return kept


# ---------------------------------------------------------------- controls

def power(stage, k):
    """The pod's strips, its readout and the light they give: 1 working, 0 dead. Anything
    between is that much of it: a shot that flickers `k` makes it flicker and fail."""
    kept = stage.kept["set"]
    k = min(1.0, max(0.0, k))
    stage.glows(kept["strip"], 6.0 * k)
    stage.glows(kept["screen"], 0.15 * k)
    stage.glows(kept["leds"], 8.0 * k)
    stage.glows(kept["text"], 5.0 * k)
    stage.glows(kept["rime"], 0.45 * k)
    for light, full in kept["pod_lights"]:
        stage.lit(light, full * k)


def readout(stage, big, small=""):
    """What the pod's screen says: a big line (12 letters fill it: "4999 Y 364 D") and a small
    one under it (up to 26). The letters glow as brightly as `power` lets them."""
    stage.words("ReadoutBig", big, size=0.075)
    stage.words("ReadoutSmall", small, size=0.034)


# The readout as the film opens on it (wake, thaw): a label over a count of years, and the count
# big, so that "YEARS ASLEEP 4,997" is read at a glance, even on a phone. Each line: how far up the
# screen its middle is, from the screen's middle, and how tall its letters are.
YEARS = dict(label=(0.112, 0.05), count=(-0.03, 0.172))


def years_shown(stage):
    """Lays the screen out for `years`: the small line moved up over the big one, which is made
    big. Once, in a shot's dress. (`readout` keeps the lines where this puts them.)"""
    for name, (z, size) in (("ReadoutSmall", YEARS["label"]), ("ReadoutBig", YEARS["count"])):
        stage.words(name, stage.thing(name).data.body, at=_screen(0.0, z), size=size, turn=(90.0 + TILT, 0.0, TURN))


def years(stage, count, label="YEARS ASLEEP"):
    """What the screen says, laid out by `years_shown`: a label over a count ("5,000"). The
    letters glow as brightly as `power` lets them."""
    stage.words("ReadoutSmall", label, size=YEARS["label"][1])
    stage.words("ReadoutBig", count, size=YEARS["count"][1])


def frost(stage, k):
    """Frost on the inside of Pao's lid: 1 frozen white over all of it, 0 clear. Between, it has
    gone from over his face first, and from the rest last, with a ragged edge."""
    _grow(stage.kept["set"]["rime"], min(1.0, max(0.0, k)))


def lid(stage, open_):
    """Pao's lid: 0 shut, 1 fully open (OPEN degrees up, about its hinge at the head of the pod)."""
    stage.kept["set"]["lid"].rotation_euler = (-math.radians(OPEN * min(1.0, max(0.0, open_))), 0.0, 0.0)


# The cold breath. When the lid lifts, the cold air in the pod spills out: over the rim (the foot
# first, as the foot lifts first) and down the pod's sides, into a pool of mist on the floor that
# creeps outwards and thins away; and a layer of it lies in the pod round whoever sits up there.
# Mist is sheets that a noise makes wispy (the kit has no such thing: see `_mist`), and in it a
# few glints of ice, thrown out and sinking (motes). All of it is worked out from the time alone.
def _stadium(long_, wide, n=64):
    """The outline of the pod's tub (a stadium, long in y), as in cryopod.forma."""
    a = 2 * math.pi * (np.arange(n) + 0.5) / n
    return np.stack([wide / 2 * np.cos(a), wide / 2 * np.sin(a) + (long_ / 2 - wide / 2) * np.sign(np.sin(a))], axis=1)


def _glints(n=1200, seed=11):
    """Glints of ice in the breath: born round the rim as the lid lifts from it (more at the foot,
    which lifts first) and in the pod, over two seconds; thrown out slowly and a little up, they
    sink as the air holds them back."""
    rng = np.random.default_rng(seed)
    s = np.where(rng.uniform(size=n) < 0.7, rng.uniform(math.pi, 2 * math.pi, n), rng.uniform(0.0, math.pi, n))
    x, y = 0.78 * np.cos(s), 0.78 * np.sin(s) + 0.3 * np.sign(np.sin(s))           # round the rim
    inside = rng.uniform(size=n) < 0.3
    x, y = np.where(inside, x * rng.uniform(0.2, 0.9, n), x), np.where(inside, y * rng.uniform(0.2, 0.9, n), y)
    at = np.stack([POD[0] + x, POD[1] + y, np.where(inside, 0.8, 0.72)], axis=1)
    return fx.burst(n, seed=seed + 1, at=at, speed=0.25, up=0.2, spread=(0.04, 0.04, 0.06), size=(0.002, 0.005), life=(2.0, 5.0), within=2.0)


_THROW = _glints()
FOG = (0.03, 0.12, 0.24)                    # the heights of the layers of mist on the floor
TUB = (0.69, 0.78)                          # and of those in the pod, over the rim


def _mist(stage, name, corners, triangles, hangs=False, shine=0.05):
    """A sheet of mist: pale where it is thick, clear where it is not, in wisps that a 4D noise
    moves through as time goes on. Lying flat, it is thickest in its middle and thins out at a
    distance its "Reach" sets (in metres, about), its wisps spreading as it does; hung (`hangs`,
    as the sheet that pours down the pod's sides) it is thickest at the top, and reaches down to
    the height its "Reach" sets, thinning out at the floor. "Amount" is how thick it is, "Drift"
    moves it through the noise, and "Fall" carries its wisps down. Set them with `_set_mist`."""
    import bpy
    m = bpy.data.materials.new(name)
    tree = m.node_tree
    tree.nodes.clear()
    new, link = tree.nodes.new, tree.links.new

    def value(label):
        node = new("ShaderNodeValue")
        node.name = label
        return node.outputs[0]

    def maths(how, a, b):
        node = new("ShaderNodeMath")
        node.operation = how
        for socket, x in zip(node.inputs, (a, b)):
            if isinstance(x, float):
                socket.default_value = x
            else:
                link(x, socket)
        return node.outputs[0]

    def ramp(x, low, high):
        node = new("ShaderNodeMapRange")
        node.inputs["From Min"].default_value, node.inputs["From Max"].default_value = low, high
        link(x, node.inputs["Value"])
        return node.outputs["Result"]

    reach, amount, drift, fall = value("Reach"), value("Amount"), value("Drift"), value("Fall")
    where = new("ShaderNodeTexCoord").outputs["Object"]
    parts = new("ShaderNodeSeparateXYZ")
    link(where, parts.inputs["Vector"])
    down = new("ShaderNodeCombineXYZ")
    link(fall, down.inputs["Z"])
    moved = new("ShaderNodeVectorMath")
    moved.operation = "ADD"
    link(where, moved.inputs[0])
    link(down.outputs[0], moved.inputs[1])
    if hangs:
        shape = maths("MULTIPLY", ramp(maths("SUBTRACT", parts.outputs["Z"], reach), 0.0, 0.3),     # down to where it has reached
                      maths("MULTIPLY", ramp(parts.outputs["Z"], 0.86, 0.76), ramp(parts.outputs["Z"], 0.0, 0.14)))   # not at its top edge, nor on the floor
        edge_on = new("ShaderNodeLayerWeight")                  # and thinner where we see it edge on, so that it has no outline
        edge_on.inputs["Blend"].default_value = 0.5
        shape = maths("MULTIPLY", shape, ramp(edge_on.outputs["Facing"], 0.85, 0.4))
        sample = moved.outputs[0]
    else:
        flat = new("ShaderNodeVectorMath")
        flat.operation = "MULTIPLY"
        flat.inputs[1].default_value = (1.0, 0.8, 0.0)          # the pod is longer than it is wide
        link(where, flat.inputs[0])
        far = new("ShaderNodeVectorMath")
        far.operation = "LENGTH"
        link(flat.outputs[0], far.inputs[0])
        shape = ramp(maths("DIVIDE", far.outputs["Value"], reach), 1.0, 0.35)
        grow = new("ShaderNodeVectorMath")                      # its wisps spread with it
        grow.operation = "SCALE"
        link(moved.outputs[0], grow.inputs[0])
        link(maths("DIVIDE", 1.4, maths("ADD", reach, 0.4)), grow.inputs["Scale"])
        sample = grow.outputs[0]
    wisps = new("ShaderNodeTexNoise")
    wisps.noise_dimensions = "4D"
    wisps.inputs["Scale"].default_value = 2.6
    wisps.inputs["Detail"].default_value = 5.0
    wisps.inputs["Roughness"].default_value = 0.6
    link(sample, wisps.inputs["Vector"])
    link(drift, wisps.inputs["W"])
    thick = maths("MULTIPLY", maths("MULTIPLY", shape, ramp(wisps.outputs["Fac"], 0.42 if hangs else 0.34, 0.7 if hangs else 0.66)), amount)
    pale = new("ShaderNodeBsdfDiffuse")
    pale.inputs["Color"].default_value = (0.78, 0.9, 0.97, 1.0)
    through = new("ShaderNodeBsdfTranslucent")                  # mist lit from behind glows
    through.inputs["Color"].default_value = (0.6, 0.86, 1.0, 1.0)
    lit = new("ShaderNodeMixShader")
    lit.inputs["Factor"].default_value = 0.4
    link(pale.outputs[0], lit.inputs[1])
    link(through.outputs[0], lit.inputs[2])
    glow = new("ShaderNodeEmission")                            # and a little of its own, from the strips it pours past
    glow.inputs["Color"].default_value = (0.55, 0.85, 1.0, 1.0)
    glow.inputs["Strength"].default_value = shine
    both = new("ShaderNodeAddShader")
    link(lit.outputs[0], both.inputs[0])
    link(glow.outputs[0], both.inputs[1])
    mix = new("ShaderNodeMixShader")
    link(thick, mix.inputs["Factor"])
    link(new("ShaderNodeBsdfTransparent").outputs[0], mix.inputs[1])
    link(both.outputs[0], mix.inputs[2])
    link(mix.outputs[0], new("ShaderNodeOutputMaterial").inputs["Surface"])
    sheet = stage.shape(name, corners, np.asarray(triangles), material=m)
    sheet.visible_shadow = sheet.visible_diffuse = False         # it darkens nothing, and lights nothing
    return sheet


def _set_mist(stage, sheet, amount, reach, drift, fall=0.0):
    nodes = sheet.active_material.node_tree.nodes
    for name, v in (("Amount", amount), ("Reach", reach), ("Drift", drift), ("Fall", fall)):
        nodes[name].outputs[0].default_value = v
    stage.hide(sheet, amount <= 0.0)


def _layer(stage, name, outline, shine=0.05):
    """A flat sheet of mist with this outline, its middle at its origin."""
    n = len(outline)
    corners = np.concatenate([[[0.0, 0.0, 0.0]], np.c_[outline, np.zeros(n)]])
    return _mist(stage, name, corners, [[0, 1 + i, 1 + (i + 1) % n] for i in range(n)], shine=shine)


def _pour(stage, name):
    """The sheet that pours down the pod's sides: rings round it, from over the rim, curling out
    over it and down to the floor, where it spreads out."""
    rings = [(0.84, 1.9, 1.3), (0.8, 2.12, 1.52), (0.72, 2.26, 1.66), (0.56, 2.3, 1.7), (0.40, 2.24, 1.64), (0.24, 2.2, 1.62),
             (0.12, 2.45, 1.9), (0.04, 2.9, 2.35), (0.01, 3.4, 2.9)]
    n = 64
    corners = np.concatenate([np.c_[_stadium(long_, wide, n), np.full(n, z)] for z, long_, wide in rings])
    triangles = []
    for r in range(len(rings) - 1):
        for i in range(n):
            a, b, c, d = r * n + i, r * n + (i + 1) % n, (r + 1) * n + i, (r + 1) * n + (i + 1) % n
            triangles += [[a, c, b], [b, c, d]]
    return _mist(stage, name, corners, triangles, hangs=True, shine=0.6)


def vapour(stage, t):
    """The cold breath that spills out of Pao's pod, `t` seconds after the lid starts to open:
    mist pours over the rim and down the pod's sides in a second or two, pools on the floor and
    creeps out over it, and lies in the pod round him; glints of ice in it sink. Nothing before
    0; at its thickest from 1 to 3; it has thinned away by 9."""
    kept = stage.kept["set"]
    places, there = fx.fly(_THROW, t, pull=0.4, air=1.2, floor=0.015)
    sizes = fx.fade(_THROW, t, at_end=0.4)
    there &= t >= 0
    if not there.any():                     # nothing to show: one mote, out of sight under the floor
        stage.motes("Vapour", np.array([[0.0, 0.0, -10.0]]), np.array([0.001]), material=kept["vapour"])
    else:
        stage.motes("Vapour", places[there], sizes[there], material=kept["vapour"], turn=_THROW["turn"][there])
    t_ = max(0.0, t)
    on = 1.0 if t >= 0 else 0.0
    for i, sheet in enumerate(kept["tub"]):             # a puff in the pod as the lid lifts, that spills out in a second or two
        _set_mist(stage, sheet, on * (0.8 - 0.25 * i) * fx.smooth(t, 0.0, 0.4) * (1.0 - fx.smooth(t, 1.0, 2.5)),
                  0.95 + 0.25 * i, 7.0 + 2.3 * i + 0.12 * t_)
    _set_mist(stage, kept["pour"], on * 1.1 * fx.smooth(t, 0.2, 0.6) * (1.0 - fx.smooth(t, 3.0, 4.0)),   # over the rim and down
              0.86 - 0.94 * fx.smooth(t, 0.1, 1.9), 5.0 + 0.1 * t_, 0.3 * t_)
    thick = on * fx.smooth(t, 0.8, 2.0) * (1.0 - fx.smooth(t, 5.5, 3.5))                                   # and out over the floor
    for i, sheet in enumerate(kept["fog"]):
        _set_mist(stage, sheet, thick * (1.2 - 0.3 * i), 1.0 + 0.5 * max(0.0, t - 0.5) ** 0.8 * (1.0 - 0.25 * i), 3.1 * i + 0.1 * t_)


def door(stage, open_):
    """The blast door: 0 shut, and the room dark; 1 wide open (DOOR_OPEN degrees, swung away
    from the room). The light from outside comes through whatever gap there is, and the door
    itself throws the shadow that makes it a wedge; in the air, a blade of light follows the gap."""
    kept = stage.kept["set"]
    k = min(1.0, max(0.0, open_))
    kept["leaf"].rotation_euler = (0.0, 0.0, -math.radians(DOOR_OPEN * k))
    gap = math.sin(math.radians(min(90.0, DOOR_OPEN * k)))
    stage.lit(kept["sun"], 4.0 if k > SHUT else 0.0)
    stage.lit(kept["spill"], 25.0 * gap)
    through = _gap(k)
    stage.hide(kept["blade"], through is None)
    if through is not None:
        stage.shape("VaultBlade", _blade(*through), BLADE)
        nodes = kept["blade"].active_material.node_tree.nodes
        for label, v in zip(("From", "To", "Top"), through):
            nodes[label].outputs[0].default_value = v
        nodes["Glow"].outputs[0].default_value = BEAM[0] * min(1.0, BEAM[2] / (through[1] - through[0])) ** 0.5


# The light through the door: where it comes in, and the blade of it in the air of the room.
GOES = -np.asarray(SUN) / np.linalg.norm(SUN)          # the way the light goes: in, down, and a little to our right
BLADE = [[0, 4, 5], [0, 5, 1], [1, 5, 6], [1, 6, 2], [2, 6, 7], [2, 7, 3], [3, 7, 4], [3, 4, 0]]    # its four long sides


def _gap(k):
    """Where the light comes through the doorway when the door is open by `k`, on the room's
    face of the wall: from x0 to x1 across, and from the sill up to z1; or None, when no light
    comes in. The door throws its shadow from outside; the left jamb and the lintel throw theirs
    through the depth of the wall."""
    if k <= SHUT:
        return None
    a = math.radians(DOOR_OPEN * k)
    wide, high = world.DOOR_WIDE, world.DOOR_HIGH
    edge_x, edge_y = wide / 2 - wide * math.cos(a), DOOR_AT[1] + 0.06 + wide * math.sin(a)    # the door's free edge
    shadow = edge_x + GOES[0] * (edge_y - DOOR_AT[1]) / -GOES[1]                           # and its shadow, on the wall's outside face
    deep = (DOOR_AT[1] - HY) / -GOES[1]                                                     # the light's way through the wall
    x0 = -wide / 2 + GOES[0] * deep
    x1 = min(wide / 2, min(wide / 2, shadow) + GOES[0] * deep)
    return None if x1 < x0 + 0.01 else (x0, x1, SILL + high + GOES[2] * deep)


def _blade(x0, x1, z1):
    """The eight corners of the blade of light that comes in through a gap (see `_gap`): the gap,
    and where each of its corners falls, on the floor (under the ramp, where it is, unseen)."""
    near = [(x0, HY, SILL), (x1, HY, SILL), (x1, HY, z1), (x0, HY, z1)]
    return near + [(x + GOES[0] * z / -GOES[2], y + GOES[1] * z / -GOES[2], 0.0) for x, y, z in near]


BEAM = (1.3, 0.45, 0.5)                     # how brightly the blade glows where it is thick, how fast it thickens (a metre),
                                            # and how wide it may be before it dims: a wide one would fog the room


def _beam(stage, name):
    """The stuff of a blade of light in dusty air. Air glows as much as there is of it in the
    light, so where a ray from the camera goes into the blade, this works out how far it goes
    through it before it comes out again (by the wall, the floor, or the blade's sides, which
    `door` gives it as "From", "To" and "Top"): the blade is brightest where we look along it,
    nothing on its far side, and its edges are soft. It fades a little away from the door, and
    lights nothing; `door` sets how brightly it glows, as "Glow". (The kit has no volumes, and
    its `shaft` is a cone: the light through a door is a wedge.)"""
    import bpy
    from kit.stage import colour
    m = bpy.data.materials.new(name)
    tree = m.node_tree
    tree.nodes.clear()
    new, link = tree.nodes.new, tree.links.new

    def maths(how, a, b=0.0):
        node = new("ShaderNodeMath")
        node.operation = how
        for socket, x in zip(node.inputs, (a, b)):
            if isinstance(x, (int, float)):
                socket.default_value = x
            else:
                link(x, socket)
        return node.outputs[0]

    def value(label):
        node = new("ShaderNodeValue")
        node.name = label
        return node.outputs[0]

    def out_of(here, rate, low, high):
        """How far a ray goes before it leaves the slab from low to high, from here, at this rate."""
        rate = maths("ADD", rate, 1e-6)                  # never quite nought: Blender gives nought for anything divided by nought
        return maths("MAXIMUM", maths("DIVIDE", maths("SUBTRACT", high, here), rate), maths("DIVIDE", maths("SUBTRACT", low, here), rate))

    seen = new("ShaderNodeNewGeometry")
    p = new("ShaderNodeSeparateXYZ")
    link(seen.outputs["Position"], p.inputs["Vector"])
    d = new("ShaderNodeSeparateXYZ")                     # the way the ray goes on: away from the camera
    link(seen.outputs["Incoming"], d.inputs["Vector"])
    dx, dy, dz = (maths("MULTIPLY", d.outputs[axis], -1.0) for axis in "XYZ")
    px, py, pz = (p.outputs[axis] for axis in "XYZ")
    gx, gz = float(GOES[0] / GOES[1]), float(GOES[2] / GOES[1])
    back = maths("SUBTRACT", py, HY)                     # followed back along the light to the wall, where it came in
    across = out_of(maths("SUBTRACT", px, maths("MULTIPLY", back, gx)), maths("SUBTRACT", dx, maths("MULTIPLY", dy, gx)), value("From"), value("To"))
    up = out_of(maths("SUBTRACT", pz, maths("MULTIPLY", back, gz)), maths("SUBTRACT", dz, maths("MULTIPLY", dy, gz)), SILL, value("Top"))
    wall = maths("DIVIDE", maths("SUBTRACT", HY, py), maths("MAXIMUM", dy, 1e-4))         # going away from it, it never gets there
    floor = maths("DIVIDE", pz, maths("MAXIMUM", maths("MULTIPLY", dz, -1.0), 1e-4))
    through = maths("MAXIMUM", maths("MINIMUM", maths("MINIMUM", across, up), maths("MINIMUM", wall, floor)), 0.0)
    thick = maths("SUBTRACT", 1.0, maths("EXPONENT", maths("MULTIPLY", through, -BEAM[1])))
    along = new("ShaderNodeMapRange")                    # from where it falls (y = 0) to the door (y = HY)
    along.inputs["From Min"].default_value, along.inputs["From Max"].default_value = 0.0, HY
    along.inputs["To Min"].default_value, along.inputs["To Max"].default_value = 0.3, 1.0
    link(py, along.inputs["Value"])
    light = new("ShaderNodeEmission")
    light.inputs["Color"].default_value = colour(SUNLIGHT)
    link(maths("MULTIPLY", maths("MULTIPLY", thick, along.outputs["Result"]), value("Glow")), light.inputs["Strength"])
    add = new("ShaderNodeAddShader")
    link(new("ShaderNodeBsdfTransparent").outputs["BSDF"], add.inputs[0])
    link(light.outputs["Emission"], add.inputs[1])
    link(add.outputs["Shader"], new("ShaderNodeOutputMaterial").inputs["Surface"])
    return m


def _haze(stage, name):
    """What is seen through the doorway: light, brightest low down, where the haze of the valley
    is. It lights nothing."""
    m = stage.glow(name, SUNLIGHT, 1.0, lights=False)
    tree = m.node_tree
    parts = tree.nodes.new("ShaderNodeSeparateXYZ")
    tree.links.new(tree.nodes.new("ShaderNodeTexCoord").outputs["Object"], parts.inputs["Vector"])
    high = tree.nodes.new("ShaderNodeMapRange")
    high.inputs["From Min"].default_value, high.inputs["From Max"].default_value = 0.0, 9.0
    high.inputs["To Min"].default_value, high.inputs["To Max"].default_value = 2.3, 1.1
    tree.links.new(parts.outputs["Z"], high.inputs["Value"])
    tree.links.new(high.outputs["Result"], tree.nodes["Glow"].inputs["Strength"])
    return m


def dust(stage, t):
    """Dust hanging in the air of the room, wandering slowly: it shows where light falls on it."""
    places, sizes = fx.hang(900, 21, (-HX + 0.5, -HY + 0.5, 0.2), (HX - 0.5, HY + 0.6, HZ - 0.4), t, speed=0.03, size=(0.003, 0.008))
    stage.motes("VaultDust", places, sizes, material=stage.kept["set"]["dust"])


def lamp(stage, k):
    """The amber emergency lamp by the door: 1 as it is, 0 out."""
    kept = stage.kept["set"]
    k = min(1.0, max(0.0, k))
    stage.lit(kept["amber"], AMBER * k)
    stage.glows(kept["amber_glow"], 6.0 * k)


# ---------------------------------------------------------------- views

def _state(stage, power_=1.0, frost_=1.0, lid_=0.0, vapour_=-1.0, door_=0.0, lamp_=1.0, says=("4999 Y 364 D", "CRYO 07   POWER 2%")):
    """Everything the controls set, at once: the views of a tour share one stage, so each sets
    all of it."""
    power(stage, power_)
    readout(stage, *says)
    frost(stage, frost_)
    lid(stage, lid_)
    vapour(stage, vapour_)
    door(stage, door_)
    lamp(stage, lamp_)
    dust(stage, stage.t)


VIEWS = {
    # The first picture: the number counting in the dark, and through the frost behind it, the
    # shape of someone asleep.
    "readout": dict(at=(2.11, -3.52, 1.3), look=(0.75, -2.75, 1.02), lens=35, focus=PLACES["readout"]["at"], blur=2.0, pao=_lying(),
                    do=lambda stage, t: _state(stage, frost_=0.95)),
    "face": dict(at=(0.05, -3.2, 2.1), look=(0.0, -2.75, 1.1), lens=45, pao=_lying(),
                 do=lambda stage, t: _state(stage, frost_=0.74)),
    # From the foot of the pod and to one side: he sits up, still half asleep, in its breath, and
    # behind him are the dead pods, two of them open and empty.
    "wake": dict(at=(1.6, -5.6, 1.95), look=(-0.25, -2.55, 0.95), lens=28,
                 pao=dict(acting.clip("sit")(0.0), eyes=mf.lids(0.55, 0.15), head_nod=6.0, head_tilt=-7.0, mouth=0.1, **PLACES["sit"]),
                 t=1.6, do=lambda stage, t: _state(stage, power_=0.8, frost_=0.0, lid_=1.0, vapour_=t, says=("5000 Y 000 D", "CRYO 07   POWER 2%"))),
    "rows": dict(at=(1.0, 5.2, 3.3), look=(0.0, -3.0, 0.5), lens=26, pao=_lying(),
                 do=lambda stage, t: _state(stage)),
    # He leans on the door, and the light cuts in past its edge.
    "door": dict(at=(0.45, 1.5, 1.35), look=(0.0, 6.5, 2.1), lens=26,
                 pao=dict(arm_l=mf.arm(8, 82, 4, 22), arm_r=mf.arm(8, 82, 4, 22), bow=8.0, **PLACES["door"]),
                 do=lambda stage, t: _state(stage, power_=0.0, frost_=0.0, lid_=1.0, door_=0.15)),
    "dark": dict(at=(6.8, -5.5, 3.4), look=(-0.5, 1.5, 0.6), lens=22, pao=dict(PLACES["aisle"], heading=160.0),
                 do=lambda stage, t: _state(stage, power_=0.0, frost_=0.0, lid_=1.0)),
}
