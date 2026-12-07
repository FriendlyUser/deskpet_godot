"""The Moon: outside, on top of Sanctuary Dome-04. Vacuum and silence, the dying Moon below and
the Earth above: the last quarter of the film, and its ending.

The set's middle is the top of the dome, where Airlock 00 opens: z = 0 there, and the dome's
floor and the plain it stands on are 48 m below. +y is the way the film ends: the escape pod
waits on a ridge that way, a little to the right, and the Earth hangs over the horizon a
little to the left. The sun is low on the left, and a little behind. What is brought:

    sets/shell.forma         the dome, whole, lowered 48 m: its burst pane (world.CRACK) taken
                             out, with a few shards left in its frame, and vapour pouring out
    props/hatch.forma        Airlock 00's iris, on the hole in the crown, its lettering read
                             from the way down
    sets/moon_crown.forma    what stands on the crown: a railing with a gate at the way down,
                             a mast with a warning lamp and a dish, a cabinet, and under the
                             hatch the airlock's well, with the lift that brings Pao up
    sets/moon_ruin.forma     the sister domes, dead, at 230 to 700 metres
    sets/moon_things.forma   the pipelines between the domes, torn, and the beacon masts
    props/escape_pod.forma   the pod, on its ridge, in the ridge's shadow
and, made here from numbers: the plain to the horizon and its boulders (moon_terrain.py), and
the Earth and the stars (sky.py).

Light: one hard low sun, the Earth's faint blue, and lamps beside what glows: the well's
rings of light, the crown's warning lamp, the pod's beacon. No air (stage.air is not for the
Moon), and no fill but the Earth: shadows here are black.

The controls are plain functions a shot calls from its tick, each setting what it moves from
its arguments alone: iris, lift, beacons, plumes, beacon, lamp, alarm (lamp is the pod's
beacon as the film has it: gold, on the film's beat), and for the pod, cheated nearer or bigger
for a shot that must read it as a ship: pod_door, pod_at, pod_lamp, mast_at. `down(s)` needs no stage: it
is where Pao's feet are on the way down from the hatch, across the crown and down the dome.
"""
import math

import numpy as np

from kit import fx, sets

from .. import moves, props, sky, world
from . import moon_terrain as land

R = world.DOME                               # the dome's radius: its floor is this far below the set's middle
CAP = R + 0.12                               # the crown's steel, from the dome's middle (shell.forma: cz(r, 0.12))
RIB = 0.2                                    # the shell's ribs, from their middle (shell.forma: RIB)
RING = (6.68, -0.467, 0.34)                  # the crown's heavy ring: how far out, how high, how thick
EDGE = 6.9                                   # where the crown's steel ends and the glass begins
HATCH_Z = 0.10                               # the hatch's seat, flush with the crown's steel
LIFT = (-1.45, HATCH_Z + 0.28)               # the lift's floor, at the bottom of the well and level with the top of the hatch's frame
WAY = 5.0                                    # the way down: degrees right of +y (the railing's gate, the line of the walk)
FLANK = 25.0                                 # how far down the dome the way is followed, along its curve, in metres
SHUT, OPEN = 18.0, -25.0                     # how far each iris blade is turned on its pin, shut and wide open, in degrees
GROUND = -R                                  # the plain
SUNLIGHT = 9.0                               # the sun's strength
READ = -140.0                                 # the hatch's lettering reads the right way up from this bearing (the airlock's view)


def _deck0(r):
    return math.sqrt(CAP * CAP - r * r) - R


# The crown's warning lamp, on its mast (moon_crown.forma: MA = 165 degrees from +x, MD = 4.3 m
# out, the lamp 6.24 m above the steel there).
MAST = (4.3 * math.cos(math.radians(165.0)), 4.3 * math.sin(math.radians(165.0)), _deck0(4.3) + 6.24)


def bearing(degrees, far=1.0, z=0.0):
    """A place by its bearing from the hatch: degrees round from +y (the way the film ends)
    towards +x, how far out, and how high."""
    a = math.radians(degrees)
    return (far * math.sin(a), far * math.cos(a), z)


def deck(r):
    """How high the outside of the dome is, r metres out from its middle: the hatch's frame,
    its plate, the crown's steel, the heavy ring round its edge, and the ribs of the glass
    below it. Where Pao's feet go."""
    if r < 1.62:
        return LIFT[1]                                            # the top of the hatch's frame (and of the lift, when it is up)
    if r < 2.7:
        return HATCH_Z                                            # the plate round the hatch
    out = math.sqrt(CAP * CAP - min(r, EDGE) ** 2) - R if r <= EDGE else -1e9
    ring = RING[1] + math.sqrt(max(0.0, RING[2] ** 2 - (r - RING[0]) ** 2)) if abs(r - RING[0]) < RING[2] else -1e9
    flank = math.sqrt((R + RIB) ** 2 - r * r) - R if RING[0] <= r < R + RIB else -1e9
    return max(out, ring, flank)


# ---------------------------------------------------------------- the way down

def _way():
    """The way down as a table: how far out from the middle (r), how far along it (metres),
    and how high, every 5 cm."""
    end = (R + RIB) * math.cos(math.acos(EDGE / (R + RIB)) - FLANK / (R + RIB))      # FLANK metres of arc below the crown's edge
    r = np.arange(0.0, end + 0.05, 0.05)
    z = np.array([deck(v) for v in r])
    along = np.concatenate([[0.0], np.cumsum(np.hypot(np.diff(r), np.diff(z)))])
    return r, along, z


_R, _ALONG, _Z = _way()


def down(s):
    """Where Pao's feet are on the way down, `s` of the way (0 to 1): from the middle of the
    hatch (on the lift, when it is up), across the crown and through the railing's gate, over
    the heavy ring, and down the ribs of the dome's flank for FLANK metres of its curve. Gives
    dict(at=(x, y, z), heading=degrees, slope=degrees): the place, the heading that faces down
    the way, and how steeply the surface falls there (0 on the level, 38 at the end)."""
    far = min(max(s, 0.0), 1.0) * _ALONG[-1]
    r = float(np.interp(far, _ALONG, _R))
    z = float(np.interp(far, _ALONG, _Z))
    i = min(len(_R) - 2, int(np.searchsorted(_ALONG, far)))
    fall = math.degrees(math.atan2(_Z[max(i - 1, 0)] - _Z[i + 1], _R[i + 1] - _R[max(i - 1, 0)]))
    x, y, _ = bearing(WAY, r)
    return dict(at=(x, y, z), heading=180.0 - WAY, slope=max(0.0, fall))


def along(s):
    """How far along the way down `s` is, in metres (the whole way is about 32)."""
    return float(min(max(s, 0.0), 1.0) * _ALONG[-1])


# ---------------------------------------------------------------- the burst pane

def _dome(h, j):
    """A point of the dome as shell.forma has it (dpt): h counts half panes round, j rings up."""
    a, e = math.radians(h * 5.0), math.radians(j * 82.0 / 9)
    return np.array([R * math.cos(e) * math.cos(a), R * math.cos(e) * math.sin(a), R * math.sin(e) - R])


def _pane():
    """The burst pane's three corners (glass_up8_0: shell.forma's tri(8, 8, 10, 8, 9, 9)),
    its middle, and the way it faces, out of the dome."""
    hm, jm = 9.0, (8 + 8 + 9) / 3.0
    corners = [_dome(hm + (h - hm) * 0.94, jm + (j - jm) * 0.94) for h, j in ((8, 8), (10, 8), (9, 9))]
    middle = sum(corners) / 3.0
    out = middle - np.array([0.0, 0.0, -R])
    return corners, middle, out / np.linalg.norm(out)


PANE, VENT, VENT_WAY = _pane()


def _shards(seed=4):
    """What is left of the burst pane: jagged teeth of glass along the three sides of its
    frame, pointing in, and nothing in the middle. Corners and triangles, for stage.shape."""
    rng = np.random.default_rng(seed)
    corners, triangles = [], []
    for a, b in ((PANE[0], PANE[1]), (PANE[1], PANE[2]), (PANE[2], PANE[0])):
        cuts = np.sort(np.concatenate([[0.0, 1.0], rng.uniform(0.05, 0.95, 4)]))
        for p, q in zip(cuts, cuts[1:]):
            if rng.uniform() < 0.25:
                continue                                            # this stretch of the frame broke clean
            tip = a + (b - a) * rng.uniform(p, q) + (VENT - (a + b) / 2) * rng.uniform(0.1, 0.42)
            tip = tip + VENT_WAY * rng.uniform(0.0, 0.12)            # bent out a little by the air that left
            n = len(corners)
            corners += [a + (b - a) * p, a + (b - a) * q, tip]
            triangles.append((n, n + 1, n + 2))
    return np.array(corners), np.array(triangles)


# ---------------------------------------------------------------- the sister domes, the pipes, the masts

def _ground(x, y):
    return float(land.height(x, y))


def _open(thing, r):
    """Cuts away the faces of a mesh whose middles lie within r of the set's upright axis.
    shell.forma's crown cap is revolved from a ring, but comes out closed over the middle,
    so the airlock's well would be roofed over under the iris."""
    import bmesh
    world = thing.matrix_world
    bm = bmesh.new()
    bm.from_mesh(thing.data)
    gone = [f for f in bm.faces if (world @ f.calc_center_median()).xy.length < r]
    bmesh.ops.delete(bm, geom=gone, context="FACES")
    bm.to_mesh(thing.data)
    bm.free()


def _pipes():
    """Where each length of pipeline lies: (kind, place, heading, pitch), kind being "run",
    "stub" (torn at its far end) or "piece" (a torn piece in the dust), and where each break
    vents: (place, way)."""
    lengths, vents = [], []
    run = 12.0
    breaks = {}
    for n, far in land.BREAKS:
        breaks.setdefault(n, []).append(far)
    for n, line in enumerate(land.PIPES):
        gone = 0.0
        for a, b in zip(line, line[1:]):
            a, b = np.array(a, float), np.array(b, float)
            long_ = float(np.linalg.norm(b - a))
            way = (b - a) / long_
            yaw = math.degrees(math.atan2(way[1], way[0]))
            k = 0.0
            while k + run <= long_ + 1e-6:
                here = a + way * k
                there = a + way * (k + run)
                z0, z1 = _ground(*here), _ground(*there)
                pitch = math.degrees(math.atan2(z1 - z0, run))
                torn = [f for f in breaks.get(n, []) if gone + k <= f < gone + k + run]
                if torn:
                    lengths.append(("stub", (here[0], here[1], z0), yaw, pitch))
                    end = here + way * 7.5
                    vents.append(((end[0], end[1], _ground(*end) + 1.5), (way[0], way[1], 0.0)))
                    side = np.array([-way[1], way[0]])
                    lie = here + way * (run + 3.0) + side * 2.5
                    lengths.append(("piece", (lie[0], lie[1], _ground(*lie)), yaw + 25.0, 0.0))
                    k += run + 9.0                                  # the gap where the length that broke away lay
                    continue
                lengths.append(("run", (here[0], here[1], z0), yaw, pitch))
                k += run
            gone += long_
    return lengths, vents


# ---------------------------------------------------------------- building the set

def _bead(stage, name, at, size, material):
    """A small round lamp: a ball of twenty faces, each cut in four."""
    t = (1.0 + math.sqrt(5.0)) / 2.0
    corners = np.array([[-1, t, 0], [1, t, 0], [-1, -t, 0], [1, -t, 0], [0, -1, t], [0, 1, t], [0, -1, -t], [0, 1, -t], [t, 0, -1], [t, 0, 1], [-t, 0, -1], [-t, 0, 1]], float)
    faces = np.array([[0, 11, 5], [0, 5, 1], [0, 1, 7], [0, 7, 10], [0, 10, 11], [1, 5, 9], [5, 11, 4], [11, 10, 2], [10, 7, 6], [7, 1, 8],
                      [3, 9, 4], [3, 4, 2], [3, 2, 6], [3, 6, 8], [3, 8, 9], [4, 9, 5], [2, 4, 11], [6, 2, 10], [8, 6, 7], [9, 8, 1]])
    corners /= np.linalg.norm(corners, axis=1, keepdims=True)
    return stage.shape(name, corners * size + np.asarray(at, float), faces, normals=corners, material=material)


def _dust(stage, name, hue, rough=1.0):
    """A material for the ground: the colours its corners were given (the "Col" of
    stage.shape), times `hue`, with fine patches of darker dust over it. (stage.mottle
    cannot be used here: it would take the place of the corners' colours.)"""
    from kit.stage import colour
    m = stage.paint(name, hue, rough=rough)
    tree = m.node_tree
    bsdf = tree.nodes["Principled BSDF"]
    col = tree.nodes.new("ShaderNodeAttribute")
    col.attribute_name = "Col"
    where = tree.nodes.new("ShaderNodeTexCoord")
    patches = tree.nodes.new("ShaderNodeTexNoise")
    patches.inputs["Scale"].default_value, patches.inputs["Detail"].default_value = 0.35, 6.0
    edge = tree.nodes.new("ShaderNodeMapRange")
    edge.inputs["From Min"].default_value, edge.inputs["From Max"].default_value = 0.4, 0.65
    edge.inputs["To Min"].default_value, edge.inputs["To Max"].default_value = 1.0, 0.8
    times = tree.nodes.new("ShaderNodeMix")
    times.data_type, times.blend_type = "RGBA", "MULTIPLY"
    times.inputs["Factor"].default_value = 1.0
    tint = tree.nodes.new("ShaderNodeMix")
    tint.data_type, tint.blend_type = "RGBA", "MULTIPLY"
    tint.inputs["Factor"].default_value = 1.0
    tint.inputs["B"].default_value = colour(hue)
    link = tree.links.new
    link(where.outputs["Object"], patches.inputs["Vector"])
    link(patches.outputs["Factor"], edge.inputs["Value"])
    link(col.outputs["Color"], tint.inputs["A"])
    link(tint.outputs["Result"], times.inputs["A"])
    link(edge.outputs["Result"], times.inputs["B"])
    link(times.outputs["Result"], bsdf.inputs["Base Color"])
    return m


def _plain(stage):
    """The plain round the dome to the horizon, a finer patch of it round the pod, and the
    boulders on it."""
    from kit.stage import linear
    patch = (land.POD[0], land.POD[1], 30.0)
    corners, triangles = land.ground(sunk=[patch])
    tint = np.array([1.0, 1.0, 1.0])
    regolith = _dust(stage, "regolith", world.ASH)
    shade = land.albedo(corners[:, 0], corners[:, 1])
    stage.shape("plain", corners, triangles, colours=np.clip(shade[:, None] * tint, 0.0, 2.0), material=regolith)
    near, cells = land.patch(land.POD, wide=60.0, cell=0.6)
    stage.shape("plain_pod", near, cells, colours=np.clip(land.albedo(near[:, 0], near[:, 1])[:, None] * tint, 0.0, 2.0), material=regolith)
    rock = stage.paint("boulder", "#7c7d80", rough=0.95)
    stage.mottle(rock, "#55565a", scale=1.5, detail=3.0, bump=0.3)
    pod = np.array(land.POD)

    def clear(x, y):
        return math.hypot(x - pod[0], y - pod[1]) > 9.0 and math.hypot(x, y) > R + 6.0
    places, sizes = land.scatter(620, 3, 60.0, 1600.0, keep=clear)
    more, bigger = land.scatter(60, 8, 120.0, 260.0, sizes=(0.4, 1.4), keep=lambda x, y: clear(x, y) and abs(math.degrees(math.atan2(x, y)) - WAY) < 25)
    # Stones round the pod, small, for its green light to catch.
    rng = np.random.default_rng(12)
    a, r = rng.uniform(0.0, 2.0 * math.pi, 90), 3.2 + 22.0 * rng.uniform(0.0, 1.0, 90) ** 1.6
    near = np.stack([pod[0] + r * np.cos(a), pod[1] + r * np.sin(a)], axis=1)
    small = rng.uniform(0.12, 0.45, 90) * rng.choice((0.7, 1.0, 1.0, 1.8), 90)
    stones, faces = land.rocks(np.concatenate([places, more, near]), np.concatenate([sizes, bigger, small]))
    stage.shape("boulders", stones, faces, material=rock)


def _ruins(stage):
    """The sister domes: moon_ruin.forma brought once for each, one of its two ruins kept."""
    out = []
    steel = stage.paint("ruin_steel", "#3c3e42", rough=0.7, metal=0.3)
    stage.mottle(steel, "#4d4239", scale=0.15, detail=3.0)
    foot = stage.paint("ruin_stone", world.CONCRETE, rough=0.95)
    glass = stage.glass("ruin_pane", tint="#dfe8f0")
    for n, ((x, y), kind, turn) in enumerate(zip(land.RUINS, land.KINDS, land.TURNS)):
        ruin = stage.bring(sets.made("pao/sets/moon_ruin.forma"), name="ruin_%d" % n, at=(x, y, GROUND + land.PADS[n]), turn=turn)
        for name, thing in ruin.items():
            if not name or thing.type != "MESH":
                continue
            if not name.startswith("r" + kind + "_"):
                stage.hide(thing)
                continue
            used = thing.material_slots[0].material.name if thing.material_slots else ""
            stage.dress(thing, glass if used.startswith("ruin_glass") else foot if used.startswith("ruin_foot") else steel)
        out.append(ruin)
    return out


def _things(stage):
    """The pipelines, laid length by length over the ground, and the beacon masts with their
    red lamps (each lamp its own material, so that each can flicker by itself)."""
    things = stage.bring(sets.made("pao/sets/moon_things.forma"))
    pipe = stage.paint("things_pipe", "#8c8d8f", rough=0.55, metal=0.4)
    stage.mottle(pipe, world.RUST, scale=0.4, detail=3.0)
    for name in ("pipe_run", "pipe_stub", "pipe_piece", "mast_legs", "mast_brace_a", "mast_brace_b", "mast_panel", "mast_guys", "mast_foot"):
        things[name].rotation_mode = "XYZ"                          # Forma's objects come turned by quaternions: stage.place turns by angles
    lengths, vents = _pipes()
    for n, (kind, at, yaw, pitch) in enumerate(lengths):
        stage.copy(things["pipe_" + kind], at=at, turn=(0.0, -pitch, yaw), name="pipe_%s_%d" % (kind, n))
    for kind in ("run", "stub", "piece"):
        stage.hide(things["pipe_" + kind])
    lamps = []
    for n, (x, y) in enumerate(land.MASTS):
        z = _ground(x, y)
        turn = 37.0 * n
        for name in ("mast_legs", "mast_brace_a", "mast_brace_b", "mast_panel", "mast_guys", "mast_foot"):
            stage.copy(things[name], at=(x, y, z), turn=(0.0, 0.0, turn), name="%s_%d" % (name, n))
        lamp = _bead(stage, "beacon_%d" % n, (x, y, z + 16.6), 0.9, stage.glow("beacon_%d" % n, world.RED, 60.0, lights=False))
        lamp.visible_diffuse = False                                # seen, and seen in glass, but it lights nothing: the ground round it would go red
        lamps.append(lamp)
    for name in ("mast_legs", "mast_brace_a", "mast_brace_b", "mast_panel", "mast_guys", "mast_foot"):
        stage.hide(things[name])
    return lamps, vents


def build(stage):
    shell = stage.bring(sets.made("pao/sets/shell.forma"), at=(0.0, 0.0, GROUND))
    hatch = stage.bring(sets.made("pao/props/hatch.forma"), at=(0.0, 0.0, HATCH_Z), turn=180.0 - READ)    # its letters read from -y as it comes
    crown = stage.bring(sets.made("pao/sets/moon_crown.forma"))
    pod_at = (land.POD[0], land.POD[1], _ground(*land.POD))
    pod = stage.bring(sets.made("pao/props/escape_pod.forma"), at=pod_at, turn=-35.0)

    # The dome's steel, weathered: the crown painted and scuffed, the ribs and the ring darker.
    # The glass is nearly clear, so that the sunlight through it is not tinted blue.
    stage.glass("dome_glass", tint="#f2f7ff")
    stage.paint("dome_rib", world.STEEL, rough=0.5, metal=0.5)
    stage.paint("dome_crown", "#4c5157", rough=0.5, metal=0.5)
    deck_ = stage.paint("crown_deck", "#9a9ea3", rough=0.6, metal=0.25)
    stage.mottle(deck_, "#6f6a62", scale=1.2, detail=5.0, sharp=0.3, rough=0.8)
    stage.dress(shell["crown_cap"], deck_)
    _open(shell["crown_cap"], 1.2)
    stage.paint("hatch_steel", "#a3a7ac", rough=0.45, metal=0.5)
    stage.paint("iris_blade", "#6d737c", rough=0.4, metal=0.6)
    stage.paint("top_steel", "#9a9ea3", rough=0.55, metal=0.3)
    # Safety yellow, baked by the sun and scoured by dust to an old ochre: still the way to the
    # gate, but out here the beacons and the Earth are the only strong colours.
    for name in ("top_yellow", "hatch_paint_yellow"):
        stage.paint(name, "#a8925f", rough=0.75)

    # The burst pane: gone, but for the teeth of glass left in its frame.
    stage.hide(shell[world.CRACK])
    corners, triangles = _shards()
    stage.shape("crack_shards", corners, triangles, material=stage.paint("crack_glass", world.FROST, rough=0.15, see=0.55), flat=True)

    _plain(stage)
    ruins = _ruins(stage)
    lamps, vents = _things(stage)

    # What glows, and the lamps beside it that give its light.
    stage.glow("top_strip", "#dfe9ff", 6.0, lights=False)
    stage.lamp(at=(0.0, 0.0, -0.3), strength=80.0, colour="#dfe9ff", size=0.3, name="WellLight")      # just under the iris: above the lift, but when it is up
    stage.glow("top_lamp_red", world.RED, 30.0, lights=False)
    stage.glow("top_lamp_red2", world.RED, 20.0, lights=False)
    stage.glow("hatch_lamp_red", world.RED, 20.0, lights=False)
    warning = stage.lamp(at=MAST, strength=0.0, colour=world.RED, size=0.15, name="WarningLight")
    stage.glow("pod_beacon_green", world.GREEN, 30.0, lights=False)
    stage.glow("pod_window", world.CYAN, 3.0, lights=False)
    beacon_at = (pod_at[0], pod_at[1], pod_at[2] + 4.3)
    green = stage.lamp(at=beacon_at, strength=0.0, colour=world.GREEN, size=0.12, name="BeaconLight")

    # The sun, the Earth, the stars.
    stage.sun(at=tuple(100.0 * v for v in sky.SUN), strength=SUNLIGHT, colour=world.SUNLIGHT, soft=0.53, name="Sun")
    earth = sky.earth(stage)
    sky.stars(stage, 2.5)
    stage.bloom(0.35, over=1.2, size=0.6)

    # The vapour: a jet out of the burst pane and one from each torn pipe, and ice in the jet.
    ice = stage.paint("ice", "#f4f8ff", rough=0.35, glow="#e6eeff", glows=0.4)
    kept = dict(shell=shell, hatch=hatch, crown=crown, pod=pod, ruins=ruins, earth=earth, lamps=lamps, vents=vents, ice=ice,
                warning=warning, green=green, blades=[hatch["iris_blade_%d" % k] for k in range(8)])
    for blade in kept["blades"]:
        blade.rotation_mode = "XYZ"
    kept["blade_turn"] = [blade.rotation_euler[2] for blade in kept["blades"]]
    stage.kept["set"] = kept
    iris(stage, 0.0)
    lift(stage, 0.0)
    beacons(stage, 0.0)
    plumes(stage, 0.0)
    beacon(stage, 0.0)
    alarm(stage, 0.0)
    return kept


# ---------------------------------------------------------------- controls

def iris(stage, open_):
    """The hatch's eight blades: 0 shut, 1 wide open (a hole 1.4 m across: room for Pao in
    his helmet, and the lift). Each blade turns on its own pin."""
    kept = stage.kept["set"]
    k = min(max(open_, 0.0), 1.0)
    for blade, rest in zip(kept["blades"], kept["blade_turn"]):
        blade.rotation_euler[2] = rest + math.radians(SHUT + (OPEN - SHUT) * k)


def lift(stage, up):
    """The lift in the airlock's well: 0 down at the bottom (Pao on it is out of sight below
    the iris), 1 up, its floor level with the top of the hatch's frame. Its ram follows it.
    Pao stands on it at (0, 0, lift_z(up))."""
    crown = stage.kept["set"]["crown"]
    z = lift_z(up)
    crown["top_lift"].location[2] = z
    crown["top_ram"].scale = (1.0, 1.0, max(0.05, z - 0.1 - crown["top_ram"].location[2]))


def lift_z(up):
    """How high the lift's floor is when it is `up` of the way up: where Pao's feet are on it."""
    return LIFT[0] + (LIFT[1] - LIFT[0]) * min(max(up, 0.0), 1.0)


# The red beacons: when each goes out for good as `alive` falls (the farthest first, the one
# nearest the dome last), how often each blinks, and how badly each one's lamp is failing.
DIES = (0.08, 0.65, 0.85, 0.45, 0.25)
EVERY = (1.7, 2.3, 1.3, 1.9, 2.6)
FAULT = (0.2, 0.6, 0.0, 0.85, 0.4)


def beacons(stage, t, alive=1.0):
    """The red beacons on the masts at time t: each blinks in its own rhythm, some with a
    fault in them. As `alive` goes from 1 to 0 they go out one after another, for good, each
    with a last stutter, the farthest first: alive 1 has all five lit, 0.75 four, 0.55 three,
    0.35 two, 0.2 one (the nearest), 0 none."""
    for n, lamp in enumerate(stage.kept["set"]["lamps"]):
        blink = fx.pulse(t + 0.37 * n, every=EVERY[n], on=0.55, soft=0.12)
        blink *= 1.0 - FAULT[n] * 0.5 * (1.0 + fx.noise(t, seed=20 + n, rate=3.0))
        left = (alive - DIES[n]) / 0.08                             # 1 and over: lit; 0 to 1: stuttering out; under 0: dead
        if left < 1.0:
            blink *= max(0.0, left) * (0.5 + 0.5 * math.copysign(1.0, math.sin(2 * math.pi * 7.0 * t + n)))
        stage.glows("beacon_%d" % n, 90.0 * max(0.0, blink))


def _vapour(stage, name, at, to, wide, narrow, strength, t, hue="#e8eef6", grain=1.0, flow=2.0):
    """A plume of vapour: stage.shaft's beam, but torn into streaks by noise that streams out
    along it as t goes on, so that it reads as something blowing, not as light. `grain` is how
    big its streaks are, in metres; `flow`, how fast they go, in metres a second."""
    import bpy
    stage.shaft(name, at, to, wide=wide, hue=hue, strength=strength, narrow=narrow)
    tree = bpy.data.materials[name].node_tree
    if "Wisps" not in tree.nodes:
        add, link = tree.nodes.new, tree.links.new
        scale = tree.nodes["Strength"]
        before = scale.inputs[0].links[0].from_socket
        where = add("ShaderNodeTexCoord")
        drift = add("ShaderNodeMapping")
        drift.name = "Drift"
        noise = add("ShaderNodeTexNoise")
        noise.inputs["Detail"].default_value, noise.inputs["Roughness"].default_value = 6.0, 0.62
        noise.inputs["Distortion"].default_value = 0.6
        torn = add("ShaderNodeMapRange")
        torn.inputs["From Min"].default_value, torn.inputs["From Max"].default_value = 0.42, 0.75
        torn.inputs["To Min"].default_value, torn.inputs["To Max"].default_value = 0.0, 2.2
        wisps = add("ShaderNodeMath")
        wisps.name, wisps.operation = "Wisps", "MULTIPLY"
        link(where.outputs["Object"], drift.inputs["Vector"])
        link(drift.outputs["Vector"], noise.inputs["Vector"])
        link(noise.outputs["Factor"], torn.inputs["Value"])
        fade = add("ShaderNodeMath")                                # and it thins out sooner towards its end
        fade.operation = "MULTIPLY"
        link(tree.nodes["Map Range"].outputs["Result"], fade.inputs[0])
        link(torn.outputs["Result"], fade.inputs[1])
        link(before, wisps.inputs[0])
        link(fade.outputs["Value"], wisps.inputs[1])
        link(wisps.outputs["Value"], scale.inputs[0])
        for node in tree.nodes:                                     # its edges softer than a beam's
            if node.type == "MATH" and node.operation == "POWER":
                node.inputs[1].default_value = 3.0
    drift = tree.nodes["Drift"]
    k = 1.0 / grain
    drift.inputs["Scale"].default_value = (k, k, 0.3 * k)                       # streaks: long along the plume, thin across it
    drift.inputs["Location"].default_value = (0.0, 0.0, 0.3 * k * flow * t)     # streaming away from where it starts


def plumes(stage, t, pane=1.0):
    """The vapour at time t: a burst of white out of the broken pane, with ice glinting in it,
    and a ghostly plume from each torn pipe, each one breathing and wavering by itself.
    `pane` is how hard the broken pane still blows: 1 as it bursts, 0 once the dome is empty
    (the pipes go on breathing). Where the jet is in the picture it is the brightest thing
    there, so a view that is about something else turns it down."""
    kept = stage.kept["set"]
    for n, (at, way) in enumerate([(tuple(VENT), tuple(VENT_WAY))] + list(kept["vents"])):
        at, way = np.array(at), np.array(way, float)
        jet = n == 0                                                # the broken pane's, not a pipe's
        gust = 0.75 + 0.25 * fx.noise(t, seed=40 + n, rate=0.6)
        blows = max(0.0, pane) if jet else 1.0                      # at no strength a plume is clear, and is nothing
        sway = np.array([fx.noise(t, seed=50 + n, rate=0.35), fx.noise(t, seed=60 + n, rate=0.35), 0.0]) * 0.18
        aim = way + sway + np.array([0.0, 0.0, 0.0 if jet else 0.55])
        aim /= np.linalg.norm(aim)
        long_ = (7.0 if jet else 34.0) * (0.9 + 0.15 * gust) * (0.6 + 0.4 * min(blows, 1.0))
        # The jet itself, and a wider, fainter cloud round it that rises further.
        _vapour(stage, "plume_%d" % n, tuple(at), tuple(at + aim * long_), wide=(0.75 if jet else 0.6) * long_, narrow=1.2 if jet else 1.4,
                strength=(0.9 if jet else 0.6) * gust * blows, t=t + 3.1 * n, grain=1.1 if jet else 3.0, flow=4.0 if jet else 3.0)
        up = aim + np.array([0.0, 0.0, 0.5])
        up /= np.linalg.norm(up)
        _vapour(stage, "plume_%d_haze" % n, tuple(at), tuple(at + up * long_ * 1.6), wide=1.2 * long_, narrow=2.0 if jet else 2.5,
                hue="#d6dee8", strength=(0.35 if jet else 0.25) * gust * blows, t=t + 7.7 * n, grain=2.2 if jet else 6.0, flow=2.0)
    # The ice: grains thrown out of the pane, each flying on its own line and starting again
    # when it is done, so that the jet never runs dry, however long the shot.
    rng = np.random.default_rng(9)
    count = 240
    life = rng.uniform(0.5, 1.4, count)
    age = (t + rng.uniform(0.0, 1.0, count) * life) % life
    spread = rng.normal(size=(count, 3)) * 0.3
    way = VENT_WAY[None, :] + spread
    way /= np.linalg.norm(way, axis=1, keepdims=True)
    speed = rng.uniform(2.0, 6.0, count)
    start = VENT[None, :] + rng.uniform(-1.0, 1.0, (count, 3)) * np.array([0.9, 0.9, 0.2])
    places = start + way * (speed * age)[:, None]
    places[:, 2] -= 0.5 * fx.MOON * age * age
    sizes = rng.uniform(0.025, 0.07, count) * (1.0 - age / life) * min(max(pane, 0.0), 1.0) ** 0.5
    stage.motes("plume_ice", places, sizes, material=kept["ice"], turn=rng.uniform(0, 360, count) + 200.0 * t)


def beacon(stage, t, k=1.0, hue=None):
    """The escape pod's green beacon at time t: a slow, steady pulse, once every 1.5 seconds,
    and its light on the ground round the pod. `k` from 0 (dark) to 1 (alive) scales both.
    `hue`, if given, is another colour for it, lamp and light (STORY.md now has it gold)."""
    beat = (0.5 - 0.5 * math.cos(2.0 * math.pi * t / 1.5)) ** 1.6
    level = k * (0.15 + 0.85 * beat)
    stage.glows("pod_beacon_green", 60.0 * level, hue=hue)
    # A pool of light round the pod, not a hillside of it: the long lens must see the pod as a
    # ship standing in its own light, with the dark all round.
    stage.lit(stage.kept["set"]["green"], strength=1000.0 * level, colour_=hue)


# In the film the pod's lamp is gold, as the lantern is: the caretakers' colour, not the seed's
# green. It blinks on the film's beat, once every 30 frames (two beats of the score) from frame
# 907 of the film, so every shot that sees the pod keeps the same beat, and the sound's pings
# fall on it.
FIRST_BLINK, BLINK_EVERY = 907, 30


def lamp(stage, t, k=1.0):
    """The escape pod's gold lamp, t seconds into the shot: a flash on each blink that fades
    over half a second, never quite to dark, and its light on the ground round the pod. The
    blinks are counted in the film's frames (stage.shot.start is where the shot starts), so a
    blink falls on the same frame of the film whichever shot sees it. `k` from 0 (dark) to 1."""
    shot = getattr(stage, "shot", None)
    frame = round(t * 24) + (shot.start if shot is not None else 0)
    since = ((frame - FIRST_BLINK) % BLINK_EVERY) / 24.0          # seconds since the last blink
    level = k * (0.12 + 0.88 * math.exp(-since / 0.22))
    stage.glows("pod_beacon_green", 60.0 * level, hue=world.GOLD)
    stage.lit(stage.kept["set"]["green"], strength=1000.0 * level, colour_=world.GOLD)


def alarm(stage, t, k=1.0):
    """The dome failing, seen from outside: the crown's warning lamp and the hatch's two red
    lamps pulse slowly together, once every two seconds, and the lamp's red light falls on
    the crown. `k` from 0 (all dark) to 1."""
    beat = k * (0.5 - 0.5 * math.cos(2.0 * math.pi * t / 2.0)) ** 2
    stage.glows("top_lamp_red", 40.0 * beat)
    stage.glows("hatch_lamp_red", 25.0 * beat)
    stage.glows("top_lamp_red2", 15.0 * (0.3 + 0.7 * beat) * k)
    stage.lit(stage.kept["set"]["warning"], strength=400.0 * beat)


# ---------------------------------------------------------------- the pod and the masts, cheated

# From the crown the pod is a speck: a little ship 186 m off, down on the ridge. A shot that
# must read it as a ship cheats it, as a cinema does: pod_at moves it whole, nearer or bigger,
# and mast_at puts a mast beside it. PLACES["pod"] and PLACES["masts"] are still where they
# truly stand. Its hatch (escape_pod.forma's pod_hatch, hinged on the hull's leaning wall)
# swings open with pod_door, and behind it is a doorway with the cabin's light in it.
POD_TURN = -35.0                             # how build() turns the pod: its hatch then faces the dome, nearly
HINGE_OPEN = -108.0                          # how far the hatch swings on its hinge, wide open, in degrees
DOORWAY = dict(wide=0.66, high=0.88, round_=0.17, up=2.02, out=0.012)    # the lit doorway, a little inside the hatch's outline
MAST_HIGH = 16.6                             # how high a red lamp is over its mast's foot


def _hull(z):
    """How far out the pod's leaning side wall is, at height z (escape_pod.forma's hull)."""
    return 1.22 - (z - 1.3) * 0.6 / 1.45


def _doorway(rows=14, columns=10):
    """The doorway as a panel lying on the hull, just proud of its skin and inside the hatch's
    outline: corners, triangles, and a shade at each corner, brightest low in the middle (the
    cabin's light, seen through the door) and dimmer to its edges."""
    lean = math.radians(22.5)                                        # the wall leans back this far
    upward = np.array([0.0, math.sin(lean), math.cos(lean)])         # up the wall
    inward = np.array([0.0, math.cos(lean), -math.sin(lean)])        # into the hull, square to the wall
    w, h, r = DOORWAY["wide"] / 2.0, DOORWAY["high"] / 2.0, DOORWAY["round_"]
    corners, shades, index = [], [], {}
    for i, u in enumerate(np.linspace(-h, h, rows + 1)):
        for j, x in enumerate(np.linspace(-w, w, columns + 1)):
            # pulled in at the corners, to round them as the hatch's are
            cu, cx = max(0.0, abs(u) - (h - r)), max(0.0, abs(x) - (w - r))
            if cu > 0.0 and cx > 0.0 and math.hypot(cu, cx) > r:
                s = r / math.hypot(cu, cx)
                x, u = math.copysign(w - r + cx * s, x), math.copysign(h - r + cu * s, u)
            p = np.array([x, -0.3, DOORWAY["up"]]) + u * upward
            # slid in square to the wall until it lies on the hull, a little proud of it
            s = 0.0
            for _ in range(30):
                q = p + s * inward
                s += 1.1 * (math.hypot(q[0], q[1]) - (_hull(q[2]) + DOORWAY["out"]))
            index[i, j] = len(corners)
            corners.append(p + s * inward)
            shade = (1.0 - 0.55 * (abs(x) / w) ** 2) * (1.0 - 0.45 * ((u + h) / (2.0 * h)) ** 1.5)
            shades.append((shade, shade, shade))
    triangles = []
    for i in range(rows):
        for j in range(columns):
            a, b, c, d = index[i, j], index[i, j + 1], index[i + 1, j + 1], index[i + 1, j]
            triangles += [(a, c, b), (a, d, c)]
    return np.array(corners), np.array(triangles), np.array(shades)


def _pod_parts(stage):
    """What pod_door and pod_at move, made the first time either is called: the hatch as it
    came, the lit doorway behind it and the light out of it, both hung on the pod."""
    import bpy
    from mathutils import Vector
    from kit.stage import colour
    kept = stage.kept["set"]
    if "pod_parts" in kept:
        return kept["pod_parts"]
    pod = kept["pod"]
    hatch = next(thing for name, thing in pod.items() if name.split(".")[0] == "pod_hatch")
    hatch.rotation_mode = "QUATERNION"
    shut = hatch.matrix_basis.copy()
    # The doorway's glow: the shade of each corner, warm white. It lights nothing itself (the
    # panel below does that), so that it costs nothing to render.
    lit = bpy.data.materials.get("pod_doorway") or bpy.data.materials.new("pod_doorway")
    tree = lit.node_tree
    tree.nodes.clear()
    shade = tree.nodes.new("ShaderNodeAttribute")
    shade.attribute_name = "Col"
    tint = tree.nodes.new("ShaderNodeMix")
    tint.data_type, tint.blend_type = "RGBA", "MULTIPLY"
    tint.inputs["Factor"].default_value = 1.0
    tint.inputs["B"].default_value = colour("#ffcf94")
    glow = tree.nodes.new("ShaderNodeEmission")
    glow.name = "Glow"
    glow.inputs["Strength"].default_value = 0.0
    out = tree.nodes.new("ShaderNodeOutputMaterial")
    tree.links.new(shade.outputs["Color"], tint.inputs["A"])
    tree.links.new(tint.outputs["Result"], glow.inputs["Color"])
    tree.links.new(glow.outputs["Emission"], out.inputs["Surface"])
    lit.cycles.emission_sampling = "NONE"
    corners, triangles, shades = _doorway()
    door = stage.shape("pod_doorway", corners, triangles, colours=shades, material=lit)
    door.parent = pod[""]
    door.matrix_parent_inverse.identity()
    # The cabin's light out of the doorway: a soft panel just in front of it, facing out.
    lean = math.radians(22.5)
    middle = np.array([0.0, -(_hull(DOORWAY["up"]) + 0.05), DOORWAY["up"]])
    facing = Vector((0.0, -math.cos(lean), math.sin(lean)))
    light = stage.panel(at=tuple(middle), look=tuple(middle + np.array(facing)), strength=0.0, colour="#ffe2b8", size=(0.6, 0.8), name="PodDoorLight")
    light.parent = pod[""]
    light.matrix_parent_inverse.identity()
    light.location = tuple(middle)
    light.rotation_mode = "QUATERNION"
    light.rotation_quaternion = facing.to_track_quat("-Z", "Y")
    kept["pod_parts"] = dict(hatch=hatch, shut=shut, doorway=lit, door=door, light=light)
    return kept["pod_parts"]


def pod_door(stage, open_, glows=1.0):
    """The pod's hatch: 0 shut, 1 swung wide open on its hinge. As it opens the doorway behind
    it is seen lit, warm white, and the cabin's light falls out of it on what is in front of
    it. `glows` from 0 (the cabin dark) to 1."""
    from mathutils import Matrix
    parts = _pod_parts(stage)
    k = min(max(open_, 0.0), 1.0)
    parts["hatch"].matrix_basis = parts["shut"] @ Matrix.Rotation(math.radians(HINGE_OPEN * k), 4, "Z")
    lit = glows * fx.smooth(k, 0.0, 0.35)
    size = stage.kept["set"].get("pod_size", 1.0)
    stage.glows(parts["doorway"], 9.0 * lit)
    stage.lit(parts["light"], 60.0 * lit * size * size)       # a bigger pod's light reaches as much further
    stage.hide(parts["door"], k <= 0.0)


def pod_at(stage, at=None, heading=POD_TURN, size=1.0):
    """Moves the escape pod, whole: its feet to `at` (where it truly stands if None), turned to
    `heading` (as Pao's is: 0 has its hatch face -y, 90 face +x) and `size` times as big, with
    its lamp's light and its doorway's light. Its lamp blinks as lamp() has it; pod_lamp() is
    the same blink with the light made to reach as far as the pod has been made bigger."""
    from mathutils import Matrix, Vector
    kept = stage.kept["set"]
    _pod_parts(stage)
    at = PLACES["pod"] if at is None else tuple(at)
    root = kept["pod"][""]
    root.location, root.rotation_euler, root.scale = at, (0.0, 0.0, math.radians(heading)), (size,) * 3
    put = Matrix.Translation(Vector(at)) @ Matrix.Rotation(math.radians(heading), 4, "Z") @ Matrix.Scale(size, 4)
    # Its lamp's light, where build() hangs it: beside the lamp on the pod's mast, not in it,
    # where the lamp's own ball would shade it.
    kept["green"].location = put @ Vector((0.0, 0.0, 4.3))
    kept["green"].data.shadow_soft_size = 0.12 * size
    kept["pod_size"] = size


def pod_lamp(stage, t, k=1.0):
    """The pod's gold lamp as lamp() gives it, for a pod that pod_at has made bigger: the same
    blink on the same frames, and its light on the ground round its feet as wide as the pod
    is big (a light reaches as far as the square root of its strength)."""
    lamp(stage, t, k)
    stage.kept["set"]["green"].data.energy *= stage.kept["set"].get("pod_size", 1.0) ** 2


def mast_at(stage, n, at=None, turn=None, size=1.0, lamp=None):
    """Moves red beacon mast n (0 to 4) whole, with its lamp: its foot to `at` (where it truly
    stands if None), turned `turn` degrees about its upright (as built if None), and `size`
    times as tall. For a shot that cheats a mast in beside the pod. Its lamp is `lamp` times
    as big as it was made (as the mast, if None): a mast made much taller can keep a smaller
    lamp, which then does not bloom over half the sky."""
    lamp = size if lamp is None else lamp
    import bpy
    home = PLACES["masts"][n]
    at = home if at is None else tuple(at)
    for name in ("mast_legs", "mast_brace_a", "mast_brace_b", "mast_panel", "mast_guys", "mast_foot"):
        thing = bpy.data.objects["%s_%d" % (name, n)]
        thing.location = at
        thing.rotation_euler = (0.0, 0.0, math.radians(37.0 * n if turn is None else turn))
        thing.scale = (size,) * 3
    # The lamp was made round its own place, not round its object's: scaled, it would move away
    # from the set's middle, so it is moved back by as much.
    top = np.add(home, (0.0, 0.0, MAST_HIGH))
    bead = bpy.data.objects["beacon_%d" % n]
    bead.scale = (lamp,) * 3
    bead.location = tuple(np.add(at, (0.0, 0.0, MAST_HIGH * size)) - lamp * top)


# ---------------------------------------------------------------- places

def _stood(r, b):
    """Stood r metres out from the hatch on bearing b, facing out along it."""
    x, y, _ = bearing(b, r)
    return dict(at=(x, y, deck(r)), heading=180.0 - b)


PLACES = {
    "hatch": (0.0, 0.0, LIFT[1]),                               # the middle of the hatch: on the lift, when it is up
    "under": (0.0, 0.0, LIFT[0]),                               # the lift, down at the bottom of the well
    "crown": _stood(2.4, WAY),                                  # stood on the crown's plate beside the hatch, facing the way down (and the pod)
    "gate": _stood(5.7, WAY),                                   # at the railing's gate, the way down before him
    "edge": _stood(6.6, WAY),                                   # on the heavy ring at the crown's edge, past the gate, looking out over the drop
    "brink": _stood(5.7, 180.0),                                # at the railing on the far side, looking out over the sister domes
    "lookout": _stood(5.8, -10.0),                              # at the railing, facing the Earth
    "pod": (land.POD[0], land.POD[1], float(land.height(*land.POD))),     # the escape pod's feet, on its shelf on the ridge
    "beacon": (land.POD[0], land.POD[1], float(land.height(*land.POD)) + 4.3),   # its green lamp
    "earth": sky.EARTH,                                         # the way to the Earth: a direction, one long
    "sun": sky.SUN,                                             # the way to the sun
    "crack": tuple(float(v) for v in VENT),                     # the middle of the burst pane, where the vapour comes out
    "ruins": [(x, y, GROUND + h) for (x, y), h in zip(land.RUINS, land.PADS)],   # the sister domes' middles, on the plain
    "masts": [(x, y, float(land.height(x, y))) for x, y in land.MASTS],         # the red beacons' masts
}


# ---------------------------------------------------------------- views

def _face(place, up=0.95):
    """Where Pao's face is when he stands at a place."""
    x, y, z = place["at"]
    return (x, y, z + up)


def _towards(at, way, far=100.0, up=0.0):
    """A place `far` metres from `at` in the direction `way`, raised by `up` degrees."""
    way = np.array(way, float)
    flat = math.hypot(way[0], way[1])
    rise = math.atan2(way[2], flat) + math.radians(up)
    x, y = way[0] / flat, way[1] / flat
    return (at[0] + far * x * math.cos(rise), at[1] + far * y * math.cos(rise), at[2] + far * math.sin(rise))


def _posed(place, look=None, face=None, k=1.0, t=0.0, seed=0, **more):
    """Pao stood at a place, alive, looking at something with a look on his face: for the views."""
    pose = dict(moves.alive(t, seed), at=place["at"], heading=place["heading"], **more)
    if look is not None:
        pose = moves.look_at(pose, look)
    if face:
        pose = moves.face(pose, face, k)
    return pose


def _leaping(s, up=0.6, high=1.1):
    """Pao in the air on the way down, `up` of the way through a slow leap begun at down(s)."""
    leap = moves.hop(0.35 + up * 2.0 * math.sqrt(2.0 * high / fx.MOON), high=high)
    for key in ("far_now", "air"):
        leap.pop(key, None)
    place = down(s)
    return dict(moves.alive(0.0), at=place["at"], heading=place["heading"], **leap)


def _dressed(stage, t, helmet=1.0, held=None, mirrored=True, earth=None):
    """For the tour only: Pao in his helmet (props.py), as the shots have him outside, and the
    seed capsule in his arms if `held` says how (one of props.ARMS: the view's pose must hold
    his arms that way too). A view without Pao in it has neither. A shot brings its own.
    `mirrored` False keeps him out of the dome's glass: seen from below the crown's edge, the
    glass there is a mirror, and shows a second, ghostly Pao under the first. `earth`, if
    given, is what props.mirror is told (flat=, k=, at=), so that the Earth is seen big in his
    visor, where `at` puts it; without it the visor is its true self."""
    if "moon_helmet" not in stage.kept:
        stage.kept["moon_helmet"] = props.helmet(stage)
        stage.kept["moon_capsule"] = props.capsule(stage)
    if stage.pao is not None:
        stage.pao.visible_glossy = mirrored
    props.wear(stage, stage.kept["moon_helmet"], on=helmet, t=t)
    props.mirror(stage, stage.kept["moon_helmet"], towards=sky.EARTH if earth else None, **(earth or {}))
    if held:
        props.carry(stage, stage.kept["moon_capsule"], how=held, t=t)
    else:
        stage.hide(stage.kept["moon_capsule"]["capsule"], True)


def _eye(b, r, up):
    """A camera's place: on bearing b, r metres out from the hatch, `up` above the steel there."""
    x, y, _ = bearing(b, r)
    return (x, y, deck(r) + up)


def _aim(at, b, pitch, far=100.0):
    """What a camera at `at` looks at to look along bearing b, `pitch` degrees up (or down)."""
    return _towards(at, bearing(b), far, pitch)


# Pao, where each view has him.
_RISEN = dict(_stood(2.5, -14.0), heading=180.0 - 230.0)          # on the plate beside the hatch, turned to the sun: the gate's gap behind him
_BRINK = PLACES["brink"]
_LOOK = dict(_stood(6.6, 170.0), heading=180.0 - (-10.0))         # on the near rim of the crown, his back to us, facing the Earth over it
_VISOR = dict(_stood(2.4, -140.0), heading=180.0 - (-10.0))       # on the plate by the hatch, turned to the Earth: the railing far behind him
_EARTH_EYE = _towards(_face(_LOOK, 0.45), bearing(170.0), 20.0, -7.0)
_EARTH_EYE = tuple(np.add(_EARTH_EYE, bearing(80.0, 0.7)))
# In front of him and a little below, on the side the sun is on (his left), so that the camera
# sees the lit side of his face; the Earth is behind the camera, and in his visor.
_VISOR_EYE = _towards(_face(_VISOR, 0.88), bearing(-28.0), 4.6, -8.0)
GAZE = dict(flat=0.6, k=0.25)                                    # the Earth in his visor, between his eyes: as big as that, and so strong
_HATCH_EYE = _eye(-140.0, 4.5, 0.9)
# Behind the open hatch and above it, as if on a crane: the railing, its open gate and the
# painted way through it lead the eye out to Pao in the air beyond the crown's edge, the green
# light down to his right, and the Earth over it all. A camera that also saw the dome's ribs
# under him would have to look down so far that the Earth left the frame, so the crown's steel
# is what says where he has leapt from. The burst pane is out of the frame to the right.
_END_EYE = _eye(160.0, 3.0, 3.6)

VIEWS = {
    "hatch": dict(at=_HATCH_EYE, look=_aim(_HATCH_EYE, 27.0, 5.0), lens=40, t=1.0,      # the Earth just out of the frame, to the left
                  pao=_posed(_RISEN, look=bearing(-130.0, 10.0, 6.5), face="awe", **props.ARMS["chest"]),
                  do=lambda stage, t: (iris(stage, 0.9), lift(stage, 0.0), plumes(stage, t, pane=0.3), alarm(stage, 0.0), _dressed(stage, t, held="chest"))),
    "ruin": dict(at=_eye(150.0, 0.5, 2.9), look=_aim(_eye(150.0, 0.5, 2.9), 172.0, -13.5), lens=28, t=2.0,     # his helmet and shoulders in, not cut through
                 pao=_posed(_BRINK, look=PLACES["ruins"][0], face="sad", k=0.6),
                 do=lambda stage, t: (beacons(stage, t, 1.0), plumes(stage, t), alarm(stage, 0.0), _dressed(stage, t))),
    "earth": dict(at=_EARTH_EYE, look=_aim(_EARTH_EYE, -12.0, 9.8), lens=65, t=1.0,
                  pao=_posed(_LOOK, look=tuple(1000.0 * np.array(sky.EARTH))),
                  do=lambda stage, t: (iris(stage, 1.0), lift(stage, 1.0), plumes(stage, t, pane=0.0), alarm(stage, 0.0), _dressed(stage, t, mirrored=False))),
    "visor": dict(at=_VISOR_EYE, look=_face(_VISOR, 0.8), lens=85, t=1.0,
                  pao=_posed(_VISOR, look=tuple(1000.0 * np.array(sky.EARTH)), face="wonder"),
                  do=lambda stage, t: (alarm(stage, 0.0), _dressed(stage, t, earth=GAZE))),
    "pod": dict(at=bearing(WAY, 6.4, 1.3), look=PLACES["beacon"][:2] + (PLACES["beacon"][2] - 2.2,), lens=250, t=0.75,
                do=lambda stage, t: (beacon(stage, t), _dressed(stage, t, 0.0))),
    "ending": dict(at=_END_EYE, look=_aim(_END_EYE, -9.0, -3.0), lens=26, t=0.75,
                   pao=_leaping(0.38, up=0.5),
                   do=lambda stage, t: (iris(stage, 1.0), lift(stage, 0.0), beacons(stage, t, 0.0), beacon(stage, t), plumes(stage, t, pane=0.0),
                                        alarm(stage, 0.0), _dressed(stage, t))),          # the old lights all out: only the green is left
    "high": dict(at=(260.0, -380.0, 160.0), look=(0.0, 0.0, -30.0), lens=35,
                 do=lambda stage, t: (beacons(stage, t), plumes(stage, t), beacon(stage, 0.75), _dressed(stage, t, 0.0))),
}
