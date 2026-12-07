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
    shell.forma         the dome's ribs and glass (shared with the loft and the Moon)
    props/door.forma    the vault's blast door; props/lantern.forma, the loft's lantern

Light: a late, low sun from the left and in front of the door, raking through the ribs; the soft
blue of the Earth from above; thin blue-grey air; and one warm light in the whole dome, the
lantern at the loft.
"""
import math

import numpy as np

from kit import sets

from .. import world
from . import dome_terrain as terrain

OPEN = 110.0                      # how far the blast door swings, wide open, in degrees
SUN = (-0.676, 0.676, 0.292)      # where the sun is: low, from the left of a camera at the door, and in front of it
# The lantern hangs from the end of its bracket (props/lantern.forma: its hook is at (0.9, 0, 3.0)
# in the file, and the lantern's own ring 0.675 m below that, at the end of the chain). The file is
# turned so that its bracket stands out from the loft's front wall towards -y.
HOOK = (world.LANTERN[0], world.LANTERN[1], world.LANTERN[2] + 0.675)
FLAME = (world.LANTERN[0], world.LANTERN[1], world.LANTERN[2] - 0.39)

# The spiral ramp: THE SAME NUMBERS AS dome_ramp.forma (and its radius law as dome_tree.forma's).
# Its middle line climbs from Z0 to Z1 in TURNS turns, anticlockwise seen from above, from the
# azimuth TH0, W wide, its inner edge 1.38 times the trunk's radius and 0.2 m more out from the
# trunk's own (leaning) middle.
TRUNK = 42.0                      # dome_tree.forma's H
Z0, Z1, TURNS, TH0, W = 0.55, 24.3, 2.5, -120.0, 2.0
PLANK = 0.44                      # the planks are laid this far apart along the ramp's middle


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
    here, ahead = helix(u, W / 2, 0.035), helix(min(1.0, u + 1e-3), W / 2, 0.035)
    if u >= 1.0:
        here, ahead = helix(u - 1e-3, W / 2, 0.035), here
        here = helix(1.0, W / 2, 0.035)
    way = ahead - here
    return dict(at=tuple(round(float(v), 4) for v in here), heading=round(math.degrees(math.atan2(way[0], -way[1])), 2))


def _material(thing, start):
    """The material of a thing that Forma made, by the start of its name (Blender adds .001 to
    a name that is already taken)."""
    for slot in thing.material_slots:
        if slot.material and slot.material.name.startswith(start):
            return slot.material
    raise KeyError("%s has no material called %s" % (thing.name, start))


def _silt(stage):
    """The valley floor's material: the colours the floor's mesh carries at its corners (see
    dome_terrain.mesh), broken up by drifts of paler dust, with a fine bump of dried silt."""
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
    patches.inputs["To Min"].default_value, patches.inputs["To Max"].default_value = 0.92, 1.12
    times = tree.nodes.new("ShaderNodeMix")
    times.data_type, times.blend_type = "RGBA", "MULTIPLY"
    times.inputs["Factor"].default_value = 1.0
    grain = tree.nodes.new("ShaderNodeTexNoise")
    grain.inputs["Scale"].default_value = 9.0
    grain.inputs["Detail"].default_value = 6.0
    bump = tree.nodes.new("ShaderNodeBump")
    bump.inputs["Strength"].default_value = 0.25
    link(where.outputs["Object"], drift.inputs["Vector"])
    link(drift.outputs["Factor"], patches.inputs["Value"])
    link(paint.outputs["Color"], times.inputs["A"])
    link(patches.outputs["Result"], times.inputs["B"])
    link(times.outputs["Result"], bsdf.inputs["Base Color"])
    link(where.outputs["Object"], grain.inputs["Vector"])
    link(grain.outputs["Factor"], bump.inputs["Height"])
    link(bump.outputs["Normal"], bsdf.inputs["Normal"])
    return m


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


def build(stage):
    shell = stage.bring(sets.made("pao/sets/shell.forma"))
    door_ = stage.bring(sets.made("pao/props/door.forma"), name="vault_door", at=(0.0, world.DOOR[1], 0.0), turn=180)
    valley = stage.bring(sets.made("pao/sets/dome_valley.forma"))
    grove = stage.bring(sets.made("pao/sets/dome_grove.forma"))
    tree = stage.bring(sets.made("pao/sets/dome_tree.forma"))
    spiral = stage.bring(sets.made("pao/sets/dome_ramp.forma"))
    hung = stage.bring(sets.made("pao/props/lantern.forma"), name="loft_lantern", turn=-90,
                       at=(world.LANTERN[0], world.LANTERN[1] + 0.9, world.LANTERN[2] - 2.325))
    corners, triangles, colours = terrain.mesh()
    floor = stage.shape("dome_floor", corners, triangles, colours=colours, material=_silt(stage))
    stones = _lay(stage, [valley["stone_a"], valley["stone_b"], valley["stone_c"]], *terrain.stones(), "stone")
    stalks = _lay(stage, [grove["grove_tall"], grove["grove_mid"], grove["grove_thin"], grove["grove_stump"], grove["grove_top"]], *terrain.stalks(), "bamboo")
    hero = grove["hero_stalk"]
    hero.rotation_mode = "XYZ"
    stage.place(hero, at=PLACES["hero_stalk"], turn=(2.0, -3.0, 200.0))
    laid = {name: _lay(stage, [spiral["ramp_" + name]], *where, "ramp_" + name) for name, where in _planks().items()}

    # The dome: its glass is all but invisible from inside, and costs a third of a frame; its
    # ribs are what reads. So the panes are left out.
    for name, thing in shell.items():
        if name.startswith("glass_"):
            stage.hide(thing)
    steel = _material(shell["rib0_0"], "dome_rib")
    stage.mottle(steel, "#3a3430", scale=0.6, detail=3, sharp=0.3, rough=0.8)

    # Materials: weather on everything.
    bark = _material(tree["great_tree"], "tree_bark")
    stage.mottle(bark, "#2e2620", scale=0.9, detail=6, bump=0.6, stretch=(1, 1, 5), sharp=0.55, rough=1.0)
    stage.mottle(_material(valley["wing_walls"], "valley_concrete"), "#5a5850", scale=0.8, detail=5, bump=0.1, stretch=(1, 1, 3), sharp=0.4)
    stage.mottle(_material(valley["stone_a"], "valley_stone"), "#6f6b64", scale=2.5, detail=5, bump=0.4, sharp=0.5)
    stage.mottle(_material(door_["wall"], "bunker_concrete"), "#5a5850", scale=0.8, detail=5, bump=0.1, stretch=(1, 1, 3), sharp=0.4)
    stage.glows(_material(door_["door_lamp"], "warning_lamp"), 0.0)               # the vault's warning lamp is dead
    for name, hue in (("grove_bone", "#a49d8a"), ("grove_grey", "#8e8b82")):
        stage.mottle(_material(grove["grove_tall" if name == "grove_bone" else "grove_mid"], name), hue, scale=3.0, detail=4, stretch=(1, 1, 8), sharp=0.4)
    stage.mottle(_material(spiral["ramp_plank"], "ramp_plank"), "#3e3226", scale=2.0, detail=5, stretch=(3, 1, 1), sharp=0.45, bump=0.2)

    # The lantern: its flame shows, and a small lamp beside it gives the light.
    stage.glow(_material(hung["lantern"], "lantern_flame").name, world.GOLD, glows=60.0, lights=False)
    flame = stage.lamp(at=FLAME, strength=120.0, colour=world.GOLD, size=0.06, name="LanternLight")

    # Light: the sun, low and hard, through the ribs; the Earth's light, soft and blue, from above.
    sun = stage.sun(at=SUN, strength=3.2, colour=world.SUNLIGHT, soft=0.5, name="Sun")
    earth = stage.sun(at=(0.15, -0.25, 1.0), strength=0.35, colour=world.EARTHLIGHT, soft=120.0, name="Earthlight")
    stage.sky("#000000", stars=40.0)
    stage.air("#2b3546", start=14.0, depth=120.0, thick=0.55)
    stage.bloom(0.4, over=1.2, size=0.6)
    stage.expose(0.0)
    stage.scene.view_layers[0].update()                       # so that where things are can be read, below
    return dict(shell=shell, door=door_, valley=valley, grove=grove, tree=tree, spiral=spiral, hung=hung, floor=floor,
                stones=stones, stalks=stalks, hero=hero, laid=laid, sun=sun, earth=earth, flame=flame,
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
    and how far it has swung on its chain, in degrees (along the loft's front wall)."""
    from mathutils import Matrix, Vector
    kept = stage.kept["set"]
    turn = Matrix.Translation(Vector(HOOK)) @ Matrix.Rotation(math.radians(swing), 4, "Y") @ Matrix.Translation(-Vector(HOOK))
    for name, rest in kept["rest"].items():
        stage.thing(name).matrix_world = turn @ rest
    stage.glows(_material(kept["hung"]["lantern"], "lantern_flame"), 60.0 * k)
    kept["flame"].location = turn @ Vector(FLAME)
    stage.lit(kept["flame"], 120.0 * k)


def ground(x, y):
    """How high the valley floor is at a place of the set: exactly what is drawn."""
    return terrain.ground(x, y)


# ---------------------------------------------------------------- places

def _on(x, y, heading):
    return dict(at=(x, y, round(ground(x, y), 3)), heading=heading)


def _facing(a, b):
    return round(math.degrees(math.atan2(b[0] - a[0], -(b[1] - a[1]))), 1)


_HERO = terrain.HERO
_HOLD = (_HERO[0] + 0.5 * (terrain.CLEARING[0] - _HERO[0]) / math.dist(_HERO, terrain.CLEARING),
         _HERO[1] + 0.5 * (terrain.CLEARING[1] - _HERO[1]) / math.dist(_HERO, terrain.CLEARING))

PLACES = {
    "door": dict(at=(0.0, -39.6, 1.0), heading=180.0),              # on the sill of the vault's door, facing the tree
    "landing": _on(0.0, -32.6, 180.0),                              # at the foot of the door's ramp, on the valley floor
    "grove": _on(*terrain.CLEARING, 160.0),                         # in the middle of the grove's clearing
    "stalk": _on(*_HOLD, _facing(_HOLD, _HERO)),                    # stood at the hero stalk, facing it, near enough to take hold
    "hero_stalk": (_HERO[0], _HERO[1], round(ground(*_HERO), 3)),  # the hero stalk's own foot
    "dig": _on(terrain.CLEARING[0] + 0.5, terrain.CLEARING[1] - 0.5, 200.0),   # where he digs in the silt, in the clearing
    "tree_foot": ramp(0.0),                                         # where the spiral ramp starts, on its first plank
    "fork": ramp(1.0),                                              # where it arrives, on the platform at the fork
}


# ---------------------------------------------------------------- views

def _open(stage, t):
    door(stage, 1.0)
    lantern(stage, 1.0)
    stalk(stage, True)


def _over(at, h):
    """A place h metres over the valley floor."""
    return (at[0], at[1], round(ground(at[0], at[1]) + h, 3))


VIEWS = {
    "reveal": dict(at=(0.5, -41.4, 2.8), look=(-1.0, 0.0, 14.0), lens=16, pao=dict(PLACES["door"], at=(0.0, -38.9, 1.0)), do=_open),
    "valley": dict(at=_over((17.0, -25.0), 1.7), look=(0.0, 0.0, 17.0), lens=18, do=_open),
    "grove": dict(at=_over((-6.6, -21.4), 0.9), look=(-10.0, -18.0, 1.4), lens=24, pao=PLACES["grove"], do=_open),
    "stalk": dict(at=_over((-12.6, -16.0), 1.0), look=(-10.9, -17.6, 0.9), lens=40, pao=PLACES["stalk"], do=_open),
    "lantern": dict(at=_over(terrain.CLEARING, 1.1), look=(0.0, -3.6, 44.5), lens=35, do=_open),
    "ramp": dict(at=(-21.0, -8.0, 7.0), look=ramp(1 / 3)["at"], lens=30, pao=ramp(1 / 3), do=_open),
    "down": dict(at=(5.0, -7.5, 45.5), look=(-3.0, -16.0, 0.0), lens=22, do=_open),
}
