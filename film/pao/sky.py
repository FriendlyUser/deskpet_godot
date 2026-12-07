"""The sky over the Moon: the Earth, and the stars.

    sky.earth(stage)                                 the Earth, where it hangs in the film's sky
    sky.earth(stage, towards=(0, 1, 0.3), wide=20)   or anywhere else, as big as wanted
    sky.stars(stage, bright=3.0)                     a black sky with stars in it

Every set of the film shares one sky, as it shares its axes (see world.py): EARTH is the way
to the Earth and SUN the way to the sun, from the middle of any set. Neither moves while the
film lasts. `way(bearing, up)` gives any other direction in the same terms.

The Earth is a ball in the set, far off but inside what the camera sees (5,000 m), so that
glass and a visor can mirror it. Its sea, land and cloud, its day side and night side and the
thin rim of air round it are all drawn by its material: there are no pictures to load. It is
seen, and seen in mirrors, but lights nothing by itself (a ball of light that big would make
every picture grainy). Its light on the set is a weak sun lamp from its direction, in
world.EARTHLIGHT, which `earth` puts there too.
"""
import math

import numpy as np

from . import world

FAR = 3600.0                         # how far off the Earth's middle is, in metres


def way(bearing, up):
    """A direction in the sky as (x, y, z), one long: `bearing` degrees round from +y (the
    way the film ends) towards +x, and `up` degrees above the horizon."""
    b, u = math.radians(bearing), math.radians(up)
    return (math.sin(b) * math.cos(u), math.cos(b) * math.cos(u), math.sin(u))


EARTH = way(-10.0, 9.5)              # ahead and a little to the left, low over the horizon
SUN = way(-105.0, 8.0)               # from the left and a little behind, very low: long black shadows
# The side of the Earth the sun is on, as the film shows it. The true sun would light half of
# it as seen from here; this is turned towards us, so that more of it is day (a gibbous Earth).
DAY = way(-140.0, 12.0)

# The Earth's colours, as on a screen.
DEEP = "#0a2a6e"                     # open ocean
SHALLOW = "#1f5fb8"                  # sea near the coasts
GREEN = "#3f6a35"                    # forest and grass
DRY = "#8f7b52"                      # desert and rock
ICE = "#eef4ff"
CLOUD = "#f6f9ff"
AIR = "#78bbff"                      # the rim of air
NIGHT = "#020615"


def _ball(name, middle, radius, rings=48, round_=96):
    """A ball as corners, triangles and normals, for stage.shape."""
    a = np.linspace(0.0, math.pi, rings + 1)                  # from the top down
    b = np.linspace(0.0, 2.0 * math.pi, round_, endpoint=False)
    up = np.cos(a)[:, None] * np.ones_like(b)[None, :]
    out = np.sin(a)[:, None]
    ways = np.stack([out * np.cos(b)[None, :], out * np.sin(b)[None, :], up], axis=2).reshape(-1, 3)
    i, j = np.meshgrid(np.arange(rings), np.arange(round_), indexing="ij")
    k = (i * round_ + j).ravel()
    k2 = (i * round_ + (j + 1) % round_).ravel()
    triangles = np.concatenate([np.stack([k, k + round_, k2], 1), np.stack([k2, k + round_, k2 + round_], 1)])
    return ways * radius + np.asarray(middle, float), triangles, ways


def _paint(name, lit, bright):
    """The Earth's material: everything drawn by numbers on the ball's own directions."""
    import bpy
    from kit.stage import colour
    m = bpy.data.materials.get(name) or bpy.data.materials.new(name)
    m.cycles.emission_sampling = "NONE"                          # seen, but never asked for light
    tree = m.node_tree
    tree.nodes.clear()
    add, link = tree.nodes.new, tree.links.new

    def number(op, a, b=None, value=None):
        n = add("ShaderNodeMath")
        n.operation = op
        for k, v in enumerate((a, b)):
            if v is None:
                continue
            if isinstance(v, (int, float)):
                n.inputs[k].default_value = v
            else:
                link(v, n.inputs[k])
        return n.outputs["Value"]

    def ramp(v, low, high, to=(0.0, 1.0)):
        n = add("ShaderNodeMapRange")
        n.inputs["From Min"].default_value, n.inputs["From Max"].default_value = low, high
        n.inputs["To Min"].default_value, n.inputs["To Max"].default_value = to
        n.interpolation_type = "SMOOTHSTEP"
        link(v, n.inputs["Value"])
        return n.outputs["Result"]

    def noise(where, scale, detail, rough, bent=0.0):
        n = add("ShaderNodeTexNoise")
        n.inputs["Scale"].default_value, n.inputs["Detail"].default_value = scale, detail
        n.inputs["Roughness"].default_value, n.inputs["Distortion"].default_value = rough, bent
        link(where, n.inputs["Vector"])
        return n.outputs["Factor"]

    def mix(k, a, b, how="MIX"):
        n = add("ShaderNodeMix")
        n.data_type, n.blend_type = "RGBA", how
        for socket, v in (("Factor", k), ("A", a), ("B", b)):
            if isinstance(v, str):
                n.inputs[socket].default_value = colour(v)
            elif isinstance(v, (int, float)):
                n.inputs[socket].default_value = v
            else:
                link(v, n.inputs[socket])
        return n.outputs["Result"]

    def times(v, k):
        n = add("ShaderNodeVectorMath")
        n.operation = "SCALE"
        link(v, n.inputs[0])
        if isinstance(k, (int, float)):
            n.inputs["Scale"].default_value = k
        else:
            link(k, n.inputs["Scale"])
        return n.outputs["Vector"]

    def plus(a, b):
        n = add("ShaderNodeVectorMath")
        n.operation = "ADD"
        link(a, n.inputs[0])
        link(b, n.inputs[1])
        return n.outputs["Vector"]

    where = add("ShaderNodeTexCoord").outputs["Normal"]          # which way from the ball's middle: the same at any size
    # Land and sea. The land's noise also gives the shallows, where it nearly rises out of the sea.
    lumps = noise(where, 1.25, 7.0, 0.58, 0.18)
    land = ramp(lumps, 0.535, 0.56)
    sea = mix(ramp(lumps, 0.44, 0.535), DEEP, SHALLOW)
    ground = mix(ramp(noise(where, 2.2, 4.0, 0.5), 0.42, 0.6), GREEN, DRY)
    surface = mix(land, sea, ground)
    split = add("ShaderNodeSeparateXYZ")
    link(where, split.inputs["Vector"])
    polar = number("ADD", number("ABSOLUTE", split.outputs["Z"]), number("MULTIPLY", number("SUBTRACT", lumps, 0.5), 0.3))
    surface = mix(ramp(polar, 0.86, 0.9), surface, ICE)                  # the ice caps, ragged at their edges
    # Cloud: noise pulled out along the lines of latitude, and twisted, so that it lies in
    # bands and swirls as weather does.
    stretch = add("ShaderNodeMapping")
    stretch.inputs["Scale"].default_value = (1.0, 1.0, 2.6)
    link(where, stretch.inputs["Vector"])
    swirl = noise(stretch.outputs["Vector"], 1.9, 9.0, 0.64, 1.6)
    cloud = ramp(swirl, 0.5, 0.68)
    surface = mix(times(cloud, 0.92), surface, CLOUD)
    # Day and night: how squarely the sunlight falls on each part of the ball, with a soft
    # edge between them. The night side keeps a little of its colour, very dark.
    facing = add("ShaderNodeVectorMath")
    facing.operation = "DOT_PRODUCT"
    link(add("ShaderNodeNewGeometry").outputs["Normal"], facing.inputs[0])
    facing.inputs[1].default_value = lit
    sunny = facing.outputs["Value"]
    day = ramp(sunny, -0.16, 0.62)
    shown = plus(times(surface, number("MULTIPLY", day, bright)), times(mix(0.5, NIGHT, surface, "MULTIPLY"), 0.04 * bright))
    # The rim of air: bright where we look along the edge of the ball, much more on the day side.
    edge = add("ShaderNodeLayerWeight")
    edge.inputs["Blend"].default_value = 0.5
    rim = number("POWER", edge.outputs["Facing"], 3.2)
    air = number("MULTIPLY", rim, number("ADD", ramp(sunny, -0.35, 0.4), 0.12))
    glow = add("ShaderNodeRGB")
    glow.outputs["Color"].default_value = colour(AIR)
    shown = plus(shown, times(glow.outputs["Color"], number("MULTIPLY", air, 1.6 * bright)))
    light = add("ShaderNodeEmission")
    light.inputs["Strength"].default_value = 1.0
    link(shown, light.inputs["Color"])
    out = add("ShaderNodeOutputMaterial")
    link(light.outputs["Emission"], out.inputs["Surface"])
    return m


def earth(stage, towards=EARTH, wide=14.0, lit=DAY, bright=2.2, spin=200.0, light=0.35, name="Earth"):
    """Puts the Earth in the sky: a ball `wide` degrees across as seen from the middle of the
    set (the true Earth from the Moon is two; the film's is cheated bigger), its middle FAR
    metres off in the direction `towards`. `lit` is the way the sunlight comes from to it,
    which sets its day side and its night side; `bright` is how bright its day side is, with
    1 a plain white in the picture and more blooming; `spin` turns it about its own axis, to
    show another face of it. It casts a faint blue light of its own on the set, `light`
    strong (a sun lamp of world.EARTHLIGHT from its direction; 0 for none).

    Gives the ball's object. The ball lights nothing and casts no shadow: it is seen by the
    camera, through glass and in mirrors, and that is all."""
    towards = np.asarray(towards, float) / np.linalg.norm(towards)
    lit = tuple(float(v) for v in np.asarray(lit, float) / np.linalg.norm(lit))
    radius = FAR * math.tan(math.radians(wide) / 2.0)
    corners, triangles, normals = _ball(name, (0.0, 0.0, 0.0), radius)
    ball = stage.shape(name, corners, triangles, normals=normals, material=_paint(name, lit, bright))
    ball.location = tuple(towards * FAR)
    ball.rotation_euler = (math.radians(23.0), 0.0, math.radians(spin))      # its axis tipped, as the Earth's is
    for how in ("visible_diffuse", "visible_shadow", "visible_volume_scatter"):
        setattr(ball, how, False)
    if light > 0:
        stage.sun(at=tuple(towards * 100.0), strength=light, colour=world.EARTHLIGHT, soft=wide, name=name + "light")
    return ball


def stars(stage, bright=3.0, hue="#000000"):
    """A black sky with stars in it, `bright` as bright (30 is a sky full of them with no air
    in the way, which beside the Earth is too many: a few, faint, are an artist's licence).
    The sky lights nothing."""
    stage.sky(hue, stars=bright)
