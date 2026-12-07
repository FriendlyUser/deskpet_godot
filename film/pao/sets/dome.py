"""Sanctuary Dome-04 from the inside: the dead valley, the bamboo grove, the great tree and its
treehouse. The biggest set of the film: the one that sells its scale.

The set's middle is the foot of the tree, in the middle of the dome's floor, and z = 0 is the
valley floor there. The vault's door is 40 m towards -y, in a wall at the valley's edge, and
faces the tree.

    dome_terrain.py     the valley floor: its height anywhere, its mesh, where stones and stalks stand
    dome_valley.forma   the door's wing walls, the vault's mouth, the stones' shapes
    dome_grove.forma    the dead bamboo's shapes, and the hero stalk
    dome_tree.forma     the great tree
    dome_ramp.forma     the spiral ramp round its trunk, and the platform at the fork
    dome_cabins.forma   the cabins, the loft's outside, the stairs, the rope bridges' parts
    shell.forma         the dome's ribs and glass (shared with the loft and the Moon)
    props/door.forma    the vault's blast door; props/lantern.forma, the loft's lantern

Light: a late, low sun from the left of the door (the film's sun, sky.py), raking through the
ribs; the Earth's soft blue light from low in the sky ahead (the Earth itself is hidden until a
shot shows it: see build); violet-grey air; and one warm light in the whole dome, the lantern at
the loft.

Colour: the dome is dead, and cold. Ash, bone and slate: the sun comes through the glass a cold
slate white, the bark is ash grey, the stalks bone white with no yellow in them, the cabins, the
ramp and the ropes dark ash, the floor ash and silt, the air a dusky violet-grey. Nothing in it
is warm but the lantern's gold, so that when it blinks on in S04 it is the first warm colour of
the film. The colours are in PALETTE, below, and build() paints the set with them.
"""
import math

import numpy as np

from kit import acting, sets

from .. import sky, world
from . import dome_terrain as terrain

OPEN = 150.0                      # how far the blast door swings, wide open, in degrees: back against its wall
# The film's sun (sky.SUN): from the left of a camera at the door and a little behind it. But 15
# degrees up, not 8: so low, the terraces on its side would put the grove and half the valley floor
# in their shadow.
SUN = sky.way(-105.0, 15.0)
# The lantern: world.LANTERN is the middle of its glass, which hangs at the end of its chain from
# the hook of the loft's bracket (dome_cabins.forma, as sets/loft.forma), 2.555 m over the loft's
# floor. In props/lantern.forma the hook is at (0.9, 0, 3.0), the lantern's ring 0.675 m below it,
# the middle of its glass 0.38 m below that and its flame 0.39 m. The file is turned so that it
# hangs out from the loft's front wall towards -y; its own bracket is not used.
HOOK = (world.LANTERN[0], world.LANTERN[1], world.LANTERN[2] + 0.38 + 0.675)
RING = (world.LANTERN[0], world.LANTERN[1], world.LANTERN[2] + 0.38)
FLAME = (world.LANTERN[0], world.LANTERN[1], RING[2] - 0.39)

# The spiral ramp: THE SAME NUMBERS AS dome_ramp.forma (and its radius law as dome_tree.forma's).
# Its middle line climbs from Z0 to Z1 in TURNS turns, anticlockwise seen from above, from the
# azimuth TH0, W wide, its inner edge 1.38 times the trunk's radius and 0.2 m more out from the
# trunk's own (leaning) middle.
TRUNK = 42.0                      # dome_tree.forma's H
Z0, Z1, TURNS, TH0, W = 0.55, 24.3, 2.5, -120.0, 2.0
PLANK = 0.44                      # the planks are laid this far apart along the ramp's middle
LAMP = 20.0                       # the lantern's light, in watts, as it burns
GLASS_GLOWS = 4.0                 # and how brightly its glass shows
HALO = 0.011                      # how big its glow in the air is: its radius, as a part of the picture's width
HALO_GLOWS = 2.0                  # and how bright the middle of that glow is

# The dome's colours, as on a screen: cold and dead, so that the lantern's gold is the only warm
# thing in it. Each material Forma made is painted again with these in build() (a material and
# the second colour its patches are mottled with), and the floor's colours are in dome_terrain.
SUN_HUE = "#d2d6de"               # the low sun, through the glass: a cold grey white (bluer, and the ash reads as ice)
SUN_STRENGTH = 3.6
EARTH_FILL = 0.5                  # the Earth's soft blue light from above, cast about by the glass
AIR = dict(hue="#3e3c4c", start=8.0, depth=100.0, thick=0.5)     # a dusky violet-grey twilight: the far side of the dome steps back into it
PALETTE = {
    # the great tree: ash-grey dead wood, paler where it weathered, near black in its splits,
    # dusted the grey of the valley on top
    "bark": "#55575b", "bark_pale": world.ASH, "bark_split": "#222428", "bark_dust": "#6c6f74",
    "tree_vine": ("#3c3f43", None),
    # the bamboo: bone white, with no yellow in it, and a greyer kind
    "grove_bone": ("#bebebb", "#a5a6a8"), "grove_grey": ("#97989b", "#838589"),
    # the treehouse, the spiral ramp and the bridges: dark ash wood, grey rope
    "cabin_board": ("#4c4e52", "#5b5d61"), "cabin_plank": ("#47494d", "#55575b"), "cabin_beam": ("#2d2f33", "#393b3f"),
    "cabin_wood": ("#505256", "#5e6064"), "cabin_rope": ("#74777c", None),
    "ramp_plank": ("#505256", "#3b3d41"), "ramp_beam": ("#34363a", None), "ramp_rope": ("#74777c", None), "bridge_rope": "#7c7f84",
    # concrete, stone and steel, weathered grey; the bollards' rust gone to dull dark iron
    "concrete": "#55575b", "stone": "#686a6e", "steel": "#303338", "valley_rust": ("#393b3f", None),
    # the door's hazard paint, five thousand years faded: chalky, all but grey, over grime
    "hazard": ("#8b897f", "#45474b"),
}


def helix(u, d=W / 2, dz=0.0):
    """A place on the ramp's helix (as dome_ramp.forma's hp): u from 0 to 1 up it, d metres out
    from its inner edge, dz above the middles of its planks. Works on arrays of u."""
    u = np.asarray(u, float)
    z = Z0 + (Z1 - Z0) * u
    r = 1.38 * (1.7 + 1.9 * (1 - z / TRUNK) + 4.2 / (1 + (z / 2.6) ** 2)) + 0.2 + d
    a = np.radians(TH0 + 360.0 * TURNS * u)
    return np.stack([1.3 * np.sin(np.pi * z / TRUNK) + r * np.cos(a), -0.9 * np.sin(2 * np.pi * z / TRUNK) + r * np.sin(a), z + dz], axis=-1)


# How far along the ramp's middle each of many places up its helix is: for ramp(s), which goes
# by the distance walked, and for laying the planks evenly.
_U = np.linspace(0.0, 1.0, 4001)
_ALONG = np.concatenate([[0.0], np.cumsum(np.linalg.norm(np.diff(helix(_U), axis=0), axis=1))])
RAMP_LONG = float(_ALONG[-1])     # how long the walk up the ramp is, in metres


def _up(s):
    """The helix's own u at a part s (0 to 1) of the walk up the ramp."""
    return float(np.interp(s * RAMP_LONG, _ALONG, _U))


def ramp(s):
    """Pao's place and heading on the spiral ramp, s of the way up it (0 at its foot, 1 where it
    arrives at the fork; s is the part of its length walked, so that a steady s is a steady
    walk). He walks up its middle, on the planks."""
    u = _up(s)
    near = min(u, 1.0 - 1e-3)
    way = helix(near + 1e-3, W / 2, 0.035) - helix(near, W / 2, 0.035)
    here = helix(u, W / 2, 0.035)
    return dict(at=tuple(round(float(v), 4) for v in here), heading=round(math.degrees(math.atan2(way[0], -way[1])), 2))


# The rope bridges: each from the middle of its near end (a) to the middle of its far end (b), at
# its planks' tops, sagging `sag` in the middle, its foot ropes `wide` apart. The hero bridge
# goes from the fork platform (at the azimuth 100, where dome_ramp.forma leaves a gap in the rail)
# west to the porch of cabin B; the long bridge from the landing on limb B's bough up across the
# front of the tree to the porch of cabin C (KEEP THEIR ENDS WHERE dome_cabins.forma PUTS THE
# PORCHES AND THE LANDING). Planks are missing where `gone` says (parts of the walk across, from
# and to), and one hangs down by its end from the left foot rope at each place `hanging` says.
BRIDGES = {
    "hero": dict(a=(0.054, 7.27, 24.335), b=(-14.25, 6.9, 25.3), sag=1.2, wide=1.25, gone=((0.40, 0.47), (0.655, 0.695)), hanging=(0.39, 0.70)),
    "long": dict(a=(-13.35, -2.0, 30.2), b=(-0.25, -13.45, 36.9), sag=0.55, wide=1.25, gone=((0.56, 0.585),), hanging=(0.59,)),
}
RUNG = 0.3                        # how far apart the planks of a bridge are


def span(name, t, d=0.0, up=0.0, sag=None):
    """A place on a bridge: t from 0 (its end a) to 1 (b), d metres to the right of its middle
    (walking from a), up metres over its planks' tops, on a curve sagging `sag` (the bridge's
    own unless given). Works on arrays of t."""
    one = BRIDGES[name]
    a, b = np.array(one["a"], float), np.array(one["b"], float)
    t = np.asarray(t, float)[..., None]
    right = np.array([b[1] - a[1], a[0] - b[0], 0.0])
    right /= np.linalg.norm(right)
    sag = one["sag"] if sag is None else sag
    return a + (b - a) * t + right * d + np.array([0.0, 0.0, 1.0]) * (up - 4.0 * sag * t * (1.0 - t))


def _walk(name):
    t = np.linspace(0.0, 1.0, 801)
    return t, np.concatenate([[0.0], np.cumsum(np.linalg.norm(np.diff(span(name, t), axis=0), axis=1))])


_WALKS = {name: _walk(name) for name in BRIDGES}


def _t(name, s):
    t, along = _WALKS[name]
    return np.interp(np.asarray(s, float) * along[-1], along, t)


def bridge(s, name="hero"):
    """Pao's place and heading on a rope bridge (the hero bridge, unless named), s of the way
    across it (0 at the fork platform, 1 at cabin B's porch; s is the part of its length walked).
    He walks its middle, on the planks' tops: where planks are gone, that is over the gap."""
    t = float(_t(name, s))
    near = min(t, 1.0 - 1e-3)
    way = span(name, near + 1e-3) - span(name, near)
    here = span(name, t)
    return dict(at=tuple(round(float(v), 4) for v in here), heading=round(math.degrees(math.atan2(way[0], -way[1])), 2))


def _tube(points, r, sides=6):
    """A rope's corners and triangles, along points (n, 3), r thick: for stage.shape."""
    p = np.asarray(points, float)
    way = np.gradient(p, axis=0)
    way /= np.linalg.norm(way, axis=1)[:, None]
    side = np.cross(way, [0.0, 0.0, 1.0])
    side /= np.linalg.norm(side, axis=1)[:, None]
    up = np.cross(side, way)
    a = 2.0 * np.pi * np.arange(sides) / sides
    ring = np.cos(a)[None, :, None] * side[:, None, :] + np.sin(a)[None, :, None] * up[:, None, :]
    corners = (p[:, None, :] + r * ring).reshape(-1, 3)
    i, k = np.meshgrid(np.arange(len(p) - 1), np.arange(sides), indexing="ij")
    a0, a1 = i * sides + k, i * sides + (k + 1) % sides
    triangles = np.concatenate([np.stack([a0, a1, a1 + sides], -1).reshape(-1, 3), np.stack([a0, a1 + sides, a0 + sides], -1).reshape(-1, 3)])
    return corners, triangles


def _material(thing, start):
    """The material of a thing that Forma made, by the start of its name (Blender adds .001 to
    a name that is already taken)."""
    for slot in thing.material_slots:
        if slot.material and slot.material.name.startswith(start):
            return slot.material
    raise KeyError("%s has no material called %s" % (thing.name, start))


def _repaint(stage, material, hue, patches=None, **mottled):
    """Paints a material Forma made with a colour of PALETTE: its own colour `hue`, and, if
    `patches` is given, mottled with that second colour as stage.mottle does (with `mottled`'s
    scale, stretch and the rest)."""
    from kit.stage import colour
    material.node_tree.nodes["Principled BSDF"].inputs["Base Color"].default_value = colour(hue)
    if patches:
        stage.mottle(material, patches, **mottled)
    return material


def _silt(stage):
    """The valley floor's material: the colours the floor's mesh carries at its corners (see
    dome_terrain.mesh), broken up by drifts of paler dust, with a fine bump of dried silt and long
    low ripples, which the low sun picks out. It is kept a little dark: lit flat by the sun, ash
    grey reads as snow. (It was kept a little warm as well, once; the dome is cold now, and the
    lantern's gold the only warm thing in it.)"""
    m = stage.paint("dome_silt", world.ASH, rough=1.0)
    tree = m.node_tree
    bsdf = tree.nodes["Principled BSDF"]
    link = tree.links.new
    paint = tree.nodes.new("ShaderNodeVertexColor")
    paint.layer_name = "Col"
    where = tree.nodes.new("ShaderNodeTexCoord")
    drift = tree.nodes.new("ShaderNodeTexNoise")
    drift.inputs["Scale"].default_value = 0.35
    drift.inputs["Detail"].default_value = 3.0
    patches = tree.nodes.new("ShaderNodeMapRange")
    patches.inputs["From Min"].default_value, patches.inputs["From Max"].default_value = 0.45, 0.62
    patches.inputs["To Min"].default_value, patches.inputs["To Max"].default_value = 0.8, 0.98
    times = tree.nodes.new("ShaderNodeMix")
    times.data_type, times.blend_type = "RGBA", "MULTIPLY"
    times.inputs["Factor"].default_value = 1.0
    warm = tree.nodes.new("ShaderNodeMix")                                     # (no longer warm: a little darker, and grey)
    warm.data_type, warm.blend_type = "RGBA", "MULTIPLY"
    warm.inputs["Factor"].default_value = 1.0
    warm.inputs["B"].default_value = (0.92, 0.92, 0.93, 1.0)
    grain = tree.nodes.new("ShaderNodeTexNoise")
    grain.inputs["Scale"].default_value = 9.0
    grain.inputs["Detail"].default_value = 6.0
    long_ = tree.nodes.new("ShaderNodeMapping")
    long_.inputs["Scale"].default_value = (0.35, 1.4, 1.0)                     # ripples lie across the dome, as if a wind once blew along it
    ripple = tree.nodes.new("ShaderNodeTexNoise")
    ripple.inputs["Scale"].default_value = 1.3
    ripple.inputs["Detail"].default_value = 2.0
    both = tree.nodes.new("ShaderNodeMath")
    both.operation = "MULTIPLY_ADD"
    both.inputs[1].default_value = 1.5
    bump = tree.nodes.new("ShaderNodeBump")
    bump.inputs["Strength"].default_value = 0.3
    link(where.outputs["Object"], drift.inputs["Vector"])
    link(drift.outputs["Factor"], patches.inputs["Value"])
    link(paint.outputs["Color"], times.inputs["A"])
    link(patches.outputs["Result"], times.inputs["B"])
    link(times.outputs["Result"], warm.inputs["A"])
    link(warm.outputs["Result"], bsdf.inputs["Base Color"])
    link(where.outputs["Object"], grain.inputs["Vector"])
    link(where.outputs["Object"], long_.inputs["Vector"])
    link(long_.outputs["Vector"], ripple.inputs["Vector"])
    link(ripple.outputs["Factor"], both.inputs[0])
    link(grain.outputs["Factor"], both.inputs[2])
    link(both.outputs["Value"], bump.inputs["Height"])
    link(bump.outputs["Normal"], bsdf.inputs["Normal"])
    return m


def _bark(m):
    """The great tree's bark, dead five thousand years: ash-grey wood split into long ridges,
    darker in the splits, bleached paler in broad patches where it weathered most, and dusted the
    grey of the valley on the tops of its limbs. Its bump is the splits, softer under the dust.
    No brown is left in it: it is as cold as the rest of the dome (PALETTE)."""
    from kit.stage import colour
    tree = m.node_tree
    bsdf = tree.nodes["Principled BSDF"]
    add, link = tree.nodes.new, tree.links.new
    where = add("ShaderNodeTexCoord").outputs["Object"]
    long_ = add("ShaderNodeMapping")
    long_.inputs["Scale"].default_value = (1.0, 1.0, 1.0 / 7.0)              # the splits run up the wood
    link(where, long_.inputs["Vector"])
    splits = add("ShaderNodeTexNoise")
    splits.inputs["Scale"].default_value, splits.inputs["Detail"].default_value, splits.inputs["Roughness"].default_value = 2.6, 8.0, 0.62
    link(long_.outputs["Vector"], splits.inputs["Vector"])
    patches = add("ShaderNodeTexNoise")
    patches.inputs["Scale"].default_value, patches.inputs["Detail"].default_value = 0.16, 3.0
    link(where, patches.inputs["Vector"])

    def ramp(value, low, high, to=(0.0, 1.0)):
        n = add("ShaderNodeMapRange")
        n.inputs["From Min"].default_value, n.inputs["From Max"].default_value = low, high
        n.inputs["To Min"].default_value, n.inputs["To Max"].default_value = to
        link(value, n.inputs["Value"])
        return n.outputs["Result"]

    def mix(k, a, b):
        n = add("ShaderNodeMix")
        n.data_type = "RGBA"
        for socket, v in (("Factor", k), ("A", a), ("B", b)):
            if isinstance(v, str):
                n.inputs[socket].default_value = colour(v)
            else:
                link(v, n.inputs[socket])
        return n.outputs["Result"]
    up = add("ShaderNodeSeparateXYZ")
    link(add("ShaderNodeNewGeometry").outputs["Normal"], up.inputs["Vector"])
    wood = mix(ramp(patches.outputs["Factor"], 0.42, 0.62, (0.0, 0.75)), PALETTE["bark"], PALETTE["bark_pale"])
    wood = mix(ramp(splits.outputs["Factor"], 0.5, 0.36), wood, PALETTE["bark_split"])
    # The dust on the tops of the limbs is thin, and fills their splits. Thick and pale, and the
    # splits' bump through it, it read as fur, or snow, from above.
    wood = mix(ramp(up.outputs["Z"], 0.55, 0.95, (0.0, 0.3)), wood, PALETTE["bark_dust"])
    link(wood, bsdf.inputs["Base Color"])
    bump = add("ShaderNodeBump")
    bump.inputs["Distance"].default_value = 0.08
    link(ramp(up.outputs["Z"], 0.55, 0.95, (0.9, 0.3)), bump.inputs["Strength"])
    link(splits.outputs["Factor"], bump.inputs["Height"])
    link(bump.outputs["Normal"], bsdf.inputs["Normal"])
    bsdf.inputs["Roughness"].default_value = 0.95
    return m


def _halo(stage):
    """A glow in the air round the lantern: a ball that only the camera sees, bright in its middle
    and clear at its edge. Seen from the valley floor, 45 m down, the lantern itself is a few
    points of the picture; this is what makes it read as one warm light."""
    import bpy
    m = bpy.data.materials.new("dome_halo")
    tree = m.node_tree
    tree.nodes.clear()
    add, link = tree.nodes.new, tree.links.new
    out = add("ShaderNodeOutputMaterial")
    clear = add("ShaderNodeBsdfTransparent")
    light = add("ShaderNodeEmission")
    light.name = "Glow"
    from kit.stage import colour
    light.inputs["Color"].default_value = colour(world.GOLD)
    edge = add("ShaderNodeLayerWeight")
    edge.inputs["Blend"].default_value = 0.5
    soft = add("ShaderNodeMath")
    soft.operation = "SUBTRACT"
    soft.inputs[0].default_value = 1.0
    link(edge.outputs["Facing"], soft.inputs[1])
    power = add("ShaderNodeMath")
    power.operation = "POWER"
    power.inputs[1].default_value = 8.0                 # a bright middle that falls off fast: a point, not a ball
    link(soft.outputs["Value"], power.inputs[0])
    # Only the near side of the ball glows. Were the far side to glow as well, the lantern (inside
    # the ball) would hide half of the glow in the middle, and the point would have a dark heart.
    side = add("ShaderNodeNewGeometry")
    near = add("ShaderNodeMath")
    near.operation = "SUBTRACT"
    near.inputs[0].default_value = 1.0
    link(side.outputs["Backfacing"], near.inputs[1])
    front = add("ShaderNodeMath")
    front.operation = "MULTIPLY"
    link(power.outputs["Value"], front.inputs[0])
    link(near.outputs["Value"], front.inputs[1])
    strength = add("ShaderNodeMath")
    strength.operation = "MULTIPLY"
    strength.name = "Strength"
    link(front.outputs["Value"], strength.inputs[0])
    link(strength.outputs["Value"], light.inputs["Strength"])
    both = add("ShaderNodeAddShader")
    link(clear.outputs["BSDF"], both.inputs[0])
    link(light.outputs["Emission"], both.inputs[1])
    link(both.outputs["Shader"], out.inputs["Surface"])
    a = np.linspace(0.0, np.pi, 13)
    b = np.linspace(0.0, 2.0 * np.pi, 24, endpoint=False)
    ways = np.stack([np.sin(a)[:, None] * np.cos(b)[None, :], np.sin(a)[:, None] * np.sin(b)[None, :], np.cos(a)[:, None] * np.ones_like(b)[None, :]], axis=2).reshape(-1, 3)
    i, j = np.meshgrid(np.arange(12), np.arange(24), indexing="ij")
    k, k2 = (i * 24 + j).ravel(), (i * 24 + (j + 1) % 24).ravel()
    ball = stage.shape("dome_halo", ways, np.concatenate([np.stack([k, k + 24, k2], 1), np.stack([k2, k + 24, k2 + 24], 1)]), normals=ways, material=m)
    for way in ("visible_diffuse", "visible_glossy", "visible_transmission", "visible_shadow", "visible_volume_scatter"):
        setattr(ball, way, False)
    # At the lantern, lit, and of a middling size, until lantern() fits it to the camera.
    ball.location, ball.scale = world.LANTERN, (0.6, 0.6, 0.6)
    tree.nodes["Strength"].inputs[1].default_value = HALO_GLOWS
    return ball


def _soften(things, sharp=55.0):
    """Makes round things look round. A .glb from Forma has its corners split at every edge
    sharper than 35 degrees, so a stalk of eight sides arrives as an eight-sided post, flat on
    each side: this joins the corners again and shades the surface smooth across every edge
    but those sharper than `sharp` degrees (the splinters of a break, a cut end)."""
    import bmesh
    for thing in things:
        me = thing.data
        bm = bmesh.new()
        bm.from_mesh(me)
        bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-5)
        for edge in bm.edges:
            edge.smooth = not edge.is_manifold or edge.calc_face_angle(0.0) < math.radians(sharp)
        for face in bm.faces:
            face.smooth = True
        bm.to_mesh(me)
        bm.free()
        if "custom_normal" in me.attributes:
            me.attributes.remove(me.attributes["custom_normal"])


def _lay(stage, protos, places, sizes, turns, kinds, name):
    """Copies of some shapes (protos, by kind) at places, sized and turned: stones, stalks,
    planks. The shapes themselves are hidden. Gives the copies."""
    out = []
    for proto in protos:
        proto.rotation_mode = "XYZ"                               # Forma's things come turned by quaternions, which place() does not set
    for n, (at, size, turn, kind) in enumerate(zip(places, sizes, turns, kinds)):
        out.append(stage.copy(protos[int(kind)], at=tuple(float(v) for v in at), turn=tuple(float(v) for v in turn), size=size, name="%s_%d" % (name, n)))
    for proto in protos:
        stage.hide(proto)
    return out


def _planks():
    """Where the ramp's planks, posts and brackets go: for _lay."""
    rng = np.random.default_rng(5)
    out = {}
    for name, every, d, first in (("plank", PLANK, W / 2, 0.2), ("post", 2.6, W - 0.06, 0.5), ("bracket", 3.4, W / 2, 1.0)):
        far = np.arange(first, RAMP_LONG - 0.1, every)
        u = np.interp(far, _ALONG, _U)
        at = helix(u, d, 0.0)
        ahead = helix(np.minimum(1.0, u + 1e-3), d, 0.0)
        way = ahead - at
        slope = np.degrees(np.arctan2(way[:, 2], np.hypot(way[:, 0], way[:, 1])))
        azimuth = TH0 + 360.0 * TURNS * u
        n = len(u)
        if name == "plank":
            turn = np.stack([slope + rng.uniform(-2.5, 2.5, n), rng.uniform(-1.0, 1.0, n), azimuth + rng.uniform(-2.0, 2.0, n)], axis=1)
            size = [(1.0 + rng.uniform(-0.05, 0.08), 1.0, 1.0) for _ in range(n)]
        elif name == "post":
            turn = np.stack([rng.uniform(-4, 4, n), rng.uniform(-4, 4, n), azimuth], axis=1)
            size = [1.0] * n
        else:
            turn = np.stack([np.zeros(n), np.zeros(n), azimuth], axis=1)
            size = [1.0] * n
        out[name] = (at, size, turn, np.zeros(n))
    return out


def _bridges(stage, parts):
    """The rope bridges: their ropes drawn from BRIDGES' numbers, their planks, posts and hangers
    laid along them (shapes from dome_cabins.forma, then hidden). Gives what was made."""
    from mathutils import Euler, Vector
    rope = stage.paint("bridge_rope", PALETTE["bridge_rope"], rough=1.0)
    plank, post, hanger = parts["bridge_plank"], parts["bridge_post"], parts["bridge_hanger"]
    for proto in (plank, post, hanger):
        proto.rotation_mode = "XYZ"
    rng = np.random.default_rng(11)
    made = {}
    for name, one in BRIDGES.items():
        long_ = _WALKS[name][1][-1]
        edge = one["wide"] / 2 + 0.03
        lines = []
        for d in (-edge, edge):
            lines += [span(name, np.linspace(0, 1, 56), d, -0.05), span(name, np.linspace(0, 1, 56), d, 1.0, 0.85 * one["sag"])]
        corners, triangles, n = [], [], 0
        for k, line in enumerate(lines):
            c, tri = _tube(line, 0.035 if k % 2 == 0 else 0.03)
            corners.append(c)
            triangles.append(tri + n)
            n += len(c)
        out = [stage.shape("%s_bridge_ropes" % name, np.concatenate(corners), np.concatenate(triangles), material=rope)]

        def lie(s):
            t = float(_t(name, s))
            way = span(name, min(1.0, t + 1e-3)) - span(name, max(0.0, t - 1e-3))
            return t, math.degrees(math.atan2(way[2], math.hypot(way[0], way[1]))), math.degrees(math.atan2(-way[0], way[1]))
        for k, s in enumerate(np.arange(RUNG / 2, long_ - RUNG / 4, RUNG) / long_):
            if any(a <= s <= b for a, b in one["gone"]):
                continue
            t, pitch, yaw = lie(s)
            out.append(stage.copy(plank, at=tuple(span(name, t, rng.uniform(-0.03, 0.03), -0.0225)),
                                  turn=(pitch + rng.uniform(-2, 2), rng.uniform(-1.5, 1.5), yaw + rng.uniform(-4, 4)), name="%s_bridge_plank_%d" % (name, k)))
        for k, s in enumerate(one["hanging"]):
            t, pitch, yaw = lie(s)
            turn = (pitch, 78.0 + 8 * k, yaw + 12.0)
            hang = Vector(tuple(span(name, t, -edge, -0.05))) + Euler([math.radians(a) for a in turn], "XYZ").to_matrix() @ Vector((0.6, 0.0, 0.0))
            out.append(stage.copy(plank, at=tuple(hang), turn=turn, name="%s_bridge_hanging_%d" % (name, k)))
        for k, (t, d) in enumerate([(0.0, -edge - 0.04), (0.0, edge + 0.04), (1.0, -edge - 0.04), (1.0, edge + 0.04)]):
            out.append(stage.copy(post, at=tuple(span(name, t, d, 0.0)), name="%s_bridge_post_%d" % (name, k)))
        for k, s in enumerate(np.arange(0.6, long_ - 0.3, 0.9) / long_):
            t = float(_t(name, s))
            for side, d in enumerate((-edge, edge)):
                foot, hand = span(name, t, d, -0.05), span(name, t, d, 1.0, 0.85 * one["sag"])
                out.append(stage.copy(hanger, at=tuple(foot), size=(1.0, 1.0, float(hand[2] - foot[2])), name="%s_bridge_hanger_%d_%d" % (name, k, side)))
        made[name] = out
    for proto in (plank, post, hanger):
        stage.hide(proto)
    return made


def build(stage):
    shell = stage.bring(sets.made("pao/sets/shell.forma"))
    door_ = stage.bring(sets.made("pao/props/door.forma"), name="vault_door", at=(0.0, world.DOOR[1], 0.0), turn=180)
    valley = stage.bring(sets.made("pao/sets/dome_valley.forma"))
    grove = stage.bring(sets.made("pao/sets/dome_grove.forma"))
    tree = stage.bring(sets.made("pao/sets/dome_tree.forma"))
    spiral = stage.bring(sets.made("pao/sets/dome_ramp.forma"))
    cabins = stage.bring(sets.made("pao/sets/dome_cabins.forma"))
    hung = stage.bring(sets.made("pao/props/lantern.forma"), name="loft_lantern", turn=-90, at=(RING[0], RING[1] + 0.9, RING[2] - 2.325))
    stage.hide(hung["lantern_bracket"])                       # the loft's own bracket holds it (dome_cabins.forma)
    _soften([grove[name] for name in ("grove_tall", "grove_mid", "grove_thin", "grove_stump", "grove_top", "hero_stalk")])
    corners, triangles, colours = terrain.mesh()
    floor = stage.shape("dome_floor", corners, triangles, colours=colours, material=_silt(stage))
    stones = _lay(stage, [valley["stone_a"], valley["stone_b"], valley["stone_c"]], *terrain.stones(), "stone")
    stalks = _lay(stage, [grove["grove_tall"], grove["grove_mid"], grove["grove_thin"], grove["grove_stump"], grove["grove_top"]], *terrain.stalks(), "bamboo")
    hero = grove["hero_stalk"]
    hero.rotation_mode = "XYZ"
    stage.place(hero, at=PLACES["hero_stalk"], turn=(2.0, -3.0, 200.0))
    laid = {name: _lay(stage, [spiral["ramp_" + name]], *where, "ramp_" + name) for name, where in _planks().items()}
    bridges = _bridges(stage, cabins)

    # The dome: its glass is all but invisible from inside, and costs a third of a frame; its
    # ribs are what reads. So the panes are left out.
    for name, thing in shell.items():
        if name.startswith("glass_"):
            stage.hide(thing)
    steel = _material(shell["rib0_0"], "dome_rib")
    stage.mottle(steel, PALETTE["steel"], scale=0.6, detail=3, sharp=0.3, rough=0.8)

    # Materials: weather on everything, and every one of them cold (PALETTE).
    _bark(_material(tree["great_tree"], "tree_bark"))
    _repaint(stage, _material(tree["tree_vines"], "tree_vine"), *PALETTE["tree_vine"])
    concrete = dict(scale=0.8, detail=5, bump=0.1, stretch=(1, 1, 3), sharp=0.4)
    _repaint(stage, _material(valley["wing_walls"], "valley_concrete"), "#74767a", PALETTE["concrete"], **concrete)
    _repaint(stage, _material(valley["stone_a"], "valley_stone"), "#898b8f", PALETTE["stone"], scale=2.5, detail=5, bump=0.4, sharp=0.5)
    _repaint(stage, _material(door_["wall"], "bunker_concrete"), "#74767a", PALETTE["concrete"], **concrete)
    _repaint(stage, _material(valley["wing_posts"], "valley_rust"), *PALETTE["valley_rust"])
    stage.glows(_material(door_["door_lamp"], "warning_lamp"), 0.0)               # the vault's warning lamp is dead
    # Its yellow paint has had five thousand years: faded to chalk, and chipped to the grime.
    # Fresh, it was a second warm colour in the reveal, beside the lantern's gold.
    _repaint(stage, _material(door_["ramp_rail"], "hazard_yellow"), *PALETTE["hazard"], scale=3.0, detail=4, sharp=0.6, rough=0.95)
    for name, proto in (("grove_bone", "grove_tall"), ("grove_grey", "grove_mid")):
        _repaint(stage, _material(grove[proto], name), *PALETTE[name], scale=3.0, detail=4, stretch=(1, 1, 8), sharp=0.4)
    _repaint(stage, _material(spiral["ramp_plank"], "ramp_plank"), *PALETTE["ramp_plank"], scale=2.0, detail=5, stretch=(3, 1, 1), sharp=0.45, bump=0.2)
    _repaint(stage, _material(spiral["ramp_stringers"], "ramp_beam"), *PALETTE["ramp_beam"])
    _repaint(stage, _material(spiral["ramp_ropes"], "ramp_rope"), *PALETTE["ramp_rope"])
    cabin = cabins["cabin_0"]
    for name, grain in (("cabin_board", (1, 1, 5)), ("cabin_plank", (3, 3, 1)), ("cabin_beam", (1, 1, 4)), ("cabin_wood", (1, 1, 4))):
        _repaint(stage, _material(cabin, name), *PALETTE[name], scale=2.0, detail=5, stretch=grain, sharp=0.45, bump=0.15)
    _repaint(stage, _material(cabins["stairs"], "cabin_rope"), *PALETTE["cabin_rope"])

    # The lantern: its flame and its glass show (they light nothing themselves), and a small lamp
    # at the flame gives the light. The lantern casts no shadow, so that its frame does not hold
    # the lamp's light in.
    stage.glow(_material(hung["lantern"], "lantern_flame").name, world.GOLD, glows=60.0, lights=False)
    stage.glow(_material(hung["lantern"], "lantern_glass").name, world.GOLD, glows=GLASS_GLOWS, lights=False)
    hung["lantern"].visible_shadow = False
    flame = stage.lamp(at=FLAME, strength=LAMP, colour=world.GOLD, size=0.06, name="LanternLight")
    halo = _halo(stage)

    # Light: the sun, low and hard and cold (SUN_HUE), through the ribs; the Earth's light, soft
    # and blue, from where it is in the sky (sky.py) and, cast about by the glass, from above. The
    # Earth itself is not seen from in here: it is what the film ends on, and it would be a second
    # saturated colour beside the lantern's gold, which is the only one the dome has. A shot that
    # wants it shows it (stage.hide(stage.kept["set"]["globe"], False)).
    sun = stage.sun(at=tuple(100.0 * v for v in SUN), strength=SUN_STRENGTH, colour=SUN_HUE, soft=0.5, name="Sun")
    globe = sky.earth(stage, light=0.3)
    stage.hide(globe)
    earth = stage.sun(at=(0.15, -0.25, 1.0), strength=EARTH_FILL, colour=world.EARTHLIGHT, soft=120.0, name="Earthfill")
    sky.stars(stage, bright=40.0)
    stage.air(**AIR)
    stage.bloom(0.4, over=1.2, size=0.6)
    stage.expose(0.3)
    stage.scene.view_layers[0].update()                       # so that where things are can be read, below
    return dict(shell=shell, door=door_, valley=valley, grove=grove, tree=tree, spiral=spiral, cabins=cabins, hung=hung, floor=floor,
                stones=stones, stalks=stalks, hero=hero, laid=laid, bridges=bridges, sun=sun, earth=earth, globe=globe, flame=flame, halo=halo,
                rest={o.name: o.matrix_world.copy() for o in [hung["lantern"]] + [v for k, v in hung.items() if k.startswith("chain_link")]})


# ---------------------------------------------------------------- controls

def door(stage, open_):
    """The vault's blast door: 0 shut, 1 wide open. It swings into the dome."""
    leaf = stage.kept["set"]["door"]["blast_door"]
    leaf.rotation_mode = "XYZ"
    leaf.rotation_euler = (0.0, 0.0, math.radians(-OPEN * open_))


def stalk(stage, there):
    """Shows the hero stalk (True), or takes it away (False): in the moment it crumbles."""
    stage.hide(stage.kept["set"]["hero"], not there)


def lantern(stage, k, swing=0.0):
    """The lantern at the loft: how bright its flame and its light are (1 is as it burns, 0 out),
    and how far it has swung on its chain, in degrees (along the loft's front wall).

    Its glow in the air (the halo) is sized for the camera as it is now, its place and its lens,
    so that the lantern reads as the same small warm light in any picture, as the glare of a
    lens would, and it hangs between the lantern and the camera. So call this after the camera
    is placed, as the tour's views do, and in a shot's tick (every frame) if its camera moves."""
    from mathutils import Matrix, Vector
    kept = stage.kept["set"]
    turn = Matrix.Translation(Vector(HOOK)) @ Matrix.Rotation(math.radians(swing), 4, "Y") @ Matrix.Translation(-Vector(HOOK))
    for name, rest in kept["rest"].items():
        stage.thing(name).matrix_world = turn @ rest
    stage.glows(_material(kept["hung"]["lantern"], "lantern_flame"), 60.0 * k)
    stage.glows(_material(kept["hung"]["lantern"], "lantern_glass"), GLASS_GLOWS * k)
    kept["flame"].location = turn @ Vector(FLAME)
    stage.lit(kept["flame"], LAMP * k)
    halo = kept["halo"]
    eye, at = stage.eye.matrix_world.translation, turn @ Vector(world.LANTERN)
    far = (eye - at).length
    size = max(0.3, HALO * far * 36.0 / stage.eye.data.lens)                    # the picture is far * 36 / lens metres wide there
    # The glow is brought towards the camera, and made smaller to match, so that it looks the
    # same: round the lantern itself, the loft's porch and the limbs would cut pieces out of it.
    nearer = min(3.0, 0.5 * far)
    halo.location = at + (eye - at).normalized() * nearer
    halo.scale = (size * (far - nearer) / far,) * 3
    halo.active_material.node_tree.nodes["Strength"].inputs[1].default_value = HALO_GLOWS * k


def ground(x, y):
    """How high the valley floor is at a place of the set: exactly what is drawn."""
    return terrain.ground(x, y)


# ---------------------------------------------------------------- places

def _on(x, y, heading):
    return dict(at=(x, y, round(ground(x, y), 3)), heading=heading)


def _facing(a, b):
    return round(math.degrees(math.atan2(b[0] - a[0], -(b[1] - a[1]))), 1)


# The hero stalk stands at the clearing's edge; Pao takes hold of it from beside it (not from the
# clearing's side), so that a camera in the clearing sees him side on, and his face.
_HERO = terrain.HERO
_OUT = ((_HERO[0] - terrain.CLEARING[0]) / math.dist(_HERO, terrain.CLEARING), (_HERO[1] - terrain.CLEARING[1]) / math.dist(_HERO, terrain.CLEARING))
_HOLD = (round(_HERO[0] + 0.5 * _OUT[1], 3), round(_HERO[1] - 0.5 * _OUT[0], 3))

PLACES = {
    "door": dict(at=(0.0, -39.6, 1.0), heading=180.0),              # on the sill of the vault's door, facing the tree
    "landing": _on(0.0, -32.6, 180.0),                              # at the foot of the door's ramp, on the valley floor
    "grove": _on(*terrain.CLEARING, 160.0),                         # in the middle of the grove's clearing
    "stalk": _on(*_HOLD, _facing(_HOLD, _HERO)),                    # beside the hero stalk, facing it, near enough to take hold
    "hero_stalk": (_HERO[0], _HERO[1], round(ground(*_HERO), 3)),  # the hero stalk's own foot
    "dig": _on(terrain.CLEARING[0] + 0.5, terrain.CLEARING[1] - 0.5, 200.0),   # where he digs in the silt, in the clearing
    "tree_foot": ramp(0.0),                                         # where the spiral ramp starts, on its first plank
    "fork": ramp(1.0),                                              # where it arrives, on the platform at the fork
    "bridge_a": bridge(0.0),                                        # the hero bridge's near end, at the platform's edge
    "bridge_b": bridge(1.0),                                        # its far end, at cabin B's porch
    "loft_door": dict(at=(1.2, -3.75, world.LOFT_FLOOR), heading=180.0),   # on the loft's porch, at its door, facing in
}


# ---------------------------------------------------------------- views

def _open(stage, t):
    door(stage, 1.0)
    lantern(stage, 1.0)
    stalk(stage, True)


def _over(at, h):
    """A place h metres over the valley floor."""
    return (at[0], at[1], round(ground(at[0], at[1]) + h, 3))


def _lifted(place, h):
    return (place["at"][0], place["at"][1], round(place["at"][2] + h, 3))


# Pao mid-stride, for the views that catch him on his way.
_STRIDE = acting.waddle(acting.STEP * 0.5)

VIEWS = {
    # D1: out of the vault's door, from low over its sill: down the door's ramp, whose rails lead
    # to Pao at its foot in the sun, and beyond him the valley, the grove, the tree and its
    # treehouse, and at the top the lantern's gold point, the one warm thing. The ribs arch over
    # all of it.
    "reveal": dict(at=(0.6, -39.6, 2.2), look=(-0.5, 0.0, 11.3), lens=12, pao=_on(0.2, -33.0, 182.0), do=_open),
    # The valley from its south-east edge, against the low sun: the dry floor and its long
    # shadows, the grove, the terraces, and the tree with the lantern at its top.
    "valley": dict(at=_over((20.0, -34.0), 1.7), look=(0.0, 0.0, 21.0), lens=14, do=_open),
    # D2: the grove's clearing, with Pao in it (turned side on to us, so that his face is seen:
    # the place itself faces the tree); and the hero stalk, side on, with Pao at it.
    "grove": dict(at=_over((-6.6, -21.4), 0.9), look=(-10.0, -18.0, 1.4), lens=24, pao=_on(*terrain.CLEARING, 100.0), do=_open),
    "stalk": dict(at=_over((_HOLD[0] - 3.0 * _OUT[0] - 1.3 * _OUT[1], _HOLD[1] - 3.0 * _OUT[1] + 1.3 * _OUT[0]), 0.8),
                  look=((_HOLD[0] + _HERO[0]) / 2, (_HOLD[1] + _HERO[1]) / 2, round(ground(*_HOLD) + 1.0, 3)), lens=28, pao=PLACES["stalk"], do=_open),
    # D3: from the grove's edge, up the tree past the last of the bamboo: the lantern a gold
    # point where the limbs meet, the only warm thing in the picture.
    "lantern": dict(at=_over((-4.4, -16.6), 0.8), look=(-0.3, -3.6, 41.5), lens=28, do=_open),
    # D4: the climb. Pao a third of the way up the ramp, side on, white against the dark bark of
    # the trunk; then on the hero bridge, side on, from above it on its south side: the
    # bridge sagging across the picture, a gap in its planks just ahead of him, and the valley
    # floor 24 m below.
    "ramp": dict(at=(-4.5, 13.5, 5.0), look=_lifted(ramp(1 / 3), 0.6), lens=28, pao=dict(_STRIDE, **ramp(1 / 3)), do=_open),
    "bridge": dict(at=(-7.0, -4.0, 33.0), look=(-8.4, 7.0, 23.6), lens=35, pao=dict(_STRIDE, **bridge(0.55)), do=_open),
    # The loft from outside, in the air in front of it: Pao at its door, the lantern by its window.
    "loft_out": dict(at=(-3.5, -11.0, 45.5), look=(0.3, -3.2, 44.2), lens=28, pao=PLACES["loft_door"], do=_open),
    # And down: from near the crown, on its east side (the bridges are on the west), down the tree
    # at the valley. The limbs dive with the trunk to the spiral ramp far below, the grove is a
    # patch of pale sticks, and the floor is striped with the ribs' shadows.
    "down": dict(at=(6.0, -6.0, 45.0), look=(0.0, 0.0, 0.0), lens=20, do=_open),
}
