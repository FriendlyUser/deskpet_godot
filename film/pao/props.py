"""What Pao wears and holds: the helmet and its oxygen pack, the seed in its glass capsule, and
a stalk of dead bamboo that crumbles when he bites it.

Each is made by Forma (props/*.forma) and brought to the stage by a function here, which gives
a handle: a dictionary of what is needed to move it. Then, every frame, after Pao is on the
stage, a shot's tick puts it where it goes:

    def dress(stage):
        stage.kept["helmet"] = props.helmet(stage)

    def tick(stage, t):
        props.wear(stage, stage.kept["helmet"], on=fx.smooth(t, 1.0, 2.0), t=t)
        props.visor(stage, stage.kept["helmet"], k=1.0, text="O2 100")

Each of them sets everything from its arguments and from where Pao is in this frame, and from
nothing else, so that any frame can be rendered by itself.

ARMS gives the ways of holding his arms that go with each way of holding a thing: a shot merges
one into his pose (`pose.update(props.ARMS["chest"])`).
"""
import math

import numpy as np

from kit import fx, sets

from . import world

# ---------------------------------------------------------------- the stage's own pieces

def _named(things):
    """What `bring` gave, by the names the script gave them: Blender adds .001 to a name that
    is taken already, as it is when a set has a part of the same name."""
    out = {}
    for name, thing in things.items():
        out.setdefault(name.split(".")[0] if name else name, thing)
    return out


def _material(thing):
    return thing.material_slots[0].material


def _matrix(m):
    from mathutils import Matrix
    return Matrix([list(row) for row in np.asarray(m, float)])


def _np(m):
    return np.array([list(row) for row in m], float)


def _turn(x=0.0, y=0.0, z=0.0):
    """A 4 x 4 turn: about x, then y, then z, in degrees."""
    out = np.eye(4)
    for axis, a in ((0, x), (1, y), (2, z)):
        c, s = math.cos(math.radians(a)), math.sin(math.radians(a))
        r = np.eye(4)
        i, j = [(1, 2), (2, 0), (0, 1)][axis]
        r[i, i], r[i, j], r[j, i], r[j, j] = c, -s, s, c
        out = r @ out
    return out


def _moved(x=0.0, y=0.0, z=0.0):
    out = np.eye(4)
    out[:3, 3] = (x, y, z)
    return out


def _hang(stage, thing, under):
    """Hangs something made on the stage from one of the prop's own empties, so that it moves
    with it. Its place is then given in the empty's own terms."""
    thing.parent = under
    thing.matrix_parent_inverse.identity()
    return thing


def _ball(n=12):
    """A small round mesh (corners, triangles) of radius 1."""
    rings = [(math.sin(math.pi * i / n), math.cos(math.pi * i / n)) for i in range(n + 1)]
    corners = []
    for s, c in rings:
        for j in range(2 * n):
            a = math.pi * j / n
            corners.append((s * math.cos(a), s * math.sin(a), c))
    tris = []
    for i in range(n):
        for j in range(2 * n):
            a, b = i * 2 * n + j, i * 2 * n + (j + 1) % (2 * n)
            c, d = a + 2 * n, b + 2 * n
            tris += [(a, c, b), (b, c, d)]
    return np.array(corners), np.array(tris)


def _tube(points, r, around=10):
    """A round tube through some places: corners and triangles for `stage.shape`."""
    points = np.asarray(points, float)
    n = len(points)
    way = np.gradient(points, axis=0)
    way /= np.maximum(np.linalg.norm(way, axis=1, keepdims=True), 1e-9)
    side = np.cross(way, [0.0, 0.0, 1.0])
    weak = np.linalg.norm(side, axis=1) < 1e-3
    side[weak] = np.cross(way[weak], [1.0, 0.0, 0.0])
    side /= np.linalg.norm(side, axis=1, keepdims=True)
    up = np.cross(side, way)
    a = np.linspace(0, 2 * math.pi, around, endpoint=False)
    corners = (points[:, None, :] + r * (np.cos(a)[None, :, None] * side[:, None, :] + np.sin(a)[None, :, None] * up[:, None, :])).reshape(-1, 3)
    tris = []
    for i in range(n - 1):
        for j in range(around):
            p, q = i * around + j, i * around + (j + 1) % around
            tris += [(p, q, p + around), (q, q + around, p + around)]
    return corners, np.array(tris)


def _bezier(p0, p1, p2, p3, n=24):
    u = np.linspace(0.0, 1.0, n)[:, None]
    return (1 - u) ** 3 * p0 + 3 * (1 - u) ** 2 * u * p1 + 3 * (1 - u) * u * u * p2 + u ** 3 * p3


# ---------------------------------------------------------------- glass that reads

def _glassy(stage, m, tint="#ffffff", mirror=0.04, slant=5.0, rim=0.0, rim_hue="#cfe6ff", rough=0.02):
    """Glass for a bubble or a jar, made to read on a dark set. Seen straight on it mirrors
    `mirror` of what is in front of it, and more and more at a slant (`slant`: the higher, the
    later that comes); its far side lets the eye through unmirrored, so a thing seen through it
    is not doubled; light goes through it as if it were not there, so it lights what is inside
    it cleanly; and its edge glows a little (`rim`), as glass catches the light of a room, so
    that its shape is seen even against the dark."""
    from kit.stage import colour
    tree = m.node_tree
    tree.nodes.clear()
    nodes, link = tree.nodes, tree.links.new
    out = nodes.new("ShaderNodeOutputMaterial")
    path = nodes.new("ShaderNodeLightPath")
    seen = nodes.new("ShaderNodeNewGeometry")
    edge = nodes.new("ShaderNodeLayerWeight")
    edge.inputs["Blend"].default_value = 0.5
    curve = nodes.new("ShaderNodeMath")
    curve.operation = "POWER"
    curve.inputs[1].default_value = slant
    much = nodes.new("ShaderNodeMath")
    much.operation = "MULTIPLY_ADD"
    much.inputs[1].default_value = 1.0 - mirror
    much.inputs[2].default_value = mirror
    link(edge.outputs["Facing"], curve.inputs[0])
    link(curve.outputs["Value"], much.inputs[0])
    through = nodes.new("ShaderNodeBsdfTransparent")
    through.inputs["Color"].default_value = colour(tint)
    shine = nodes.new("ShaderNodeBsdfGlossy")
    shine.inputs["Roughness"].default_value = rough
    face = nodes.new("ShaderNodeMixShader")
    link(much.outputs["Value"], face.inputs["Factor"])
    link(through.outputs["BSDF"], face.inputs[1])
    link(shine.outputs["BSDF"], face.inputs[2])
    last = face.outputs["Shader"]
    if rim:
        glow = nodes.new("ShaderNodeEmission")
        glow.name = "Rim"
        glow.inputs["Color"].default_value = colour(rim_hue)
        rimmed = nodes.new("ShaderNodeMath")
        rimmed.operation = "POWER"
        rimmed.inputs[1].default_value = 3.0
        strong = nodes.new("ShaderNodeMath")
        strong.operation = "MULTIPLY"
        strong.inputs[1].default_value = rim
        link(edge.outputs["Facing"], rimmed.inputs[0])
        link(rimmed.outputs["Value"], strong.inputs[0])
        link(strong.outputs["Value"], glow.inputs["Strength"])
        both = nodes.new("ShaderNodeAddShader")
        link(last, both.inputs[0])
        link(glow.outputs["Emission"], both.inputs[1])
        last = both.outputs["Shader"]
    # Its far side, shadows and the light that bounces about the set go straight through.
    clear = nodes.new("ShaderNodeBsdfTransparent")
    skip = nodes.new("ShaderNodeMath")
    skip.operation = "MAXIMUM"
    link(path.outputs["Is Shadow Ray"], skip.inputs[0])
    link(path.outputs["Is Diffuse Ray"], skip.inputs[1])
    skip2 = nodes.new("ShaderNodeMath")
    skip2.operation = "MAXIMUM"
    link(skip.outputs["Value"], skip2.inputs[0])
    link(seen.outputs["Backfacing"], skip2.inputs[1])
    final = nodes.new("ShaderNodeMixShader")
    link(skip2.outputs["Value"], final.inputs["Factor"])
    link(last, final.inputs[1])
    link(clear.outputs["BSDF"], final.inputs[2])
    link(final.outputs["Shader"], out.inputs["Surface"])
    return m


# ---------------------------------------------------------------- the helmet

SEAT = (0.0, -0.03, 0.065)          # the middle of the bubble from the middle of his head, in his head's own terms: his face is then in the visor
PACK = (0.0, 0.40, -0.42)           # the middle of the pack in helmet.forma, from the middle of the bubble
ON_BACK = (0.0, 0.335, 0.14)        # and where it goes on him: from the middle of his belly ("body"), in his body's own terms
OUTLET = (0.0, 0.38, -0.165)        # where the hose leaves the pack, in helmet.forma
PORT = (0.0, 0.455, -0.265)         # and where it goes into the collar
READOUT = dict(radius=0.405, z=-0.19, width=44.0, gap=12.0, n=7)   # the readout inside the visor's lower rim: how far out, how high, and its arc of segments either side of the words


def helmet(stage):
    """Brings the helmet and its oxygen pack to the stage, with their materials, and gives a
    handle: the dictionary of their objects by name, and "helmet", "pack": the two empties
    that move them. `wear` puts it on Pao; a shot that wants it somewhere else (in a locker,
    in his paws) may place helmet["helmet"] itself."""
    things = _named(stage.bring(sets.made("pao/props/helmet.forma")))
    out = dict(things)
    out["helmet"], out["pack"] = things["helmet"], things["o2_pack"]
    # The two empties hang from the file's own; each is moved by itself.
    for key in ("helmet", "pack"):
        out[key].parent = None
    # Glass: the bubble clear, with an edge that catches the light, and the visor a mirror at a
    # slant, which still shows his face through it straight on.
    _glassy(stage, _material(things["helmet_shell"]), tint="#f4f9ff", mirror=0.03, slant=4.0, rim=0.35)
    _glassy(stage, _material(things["helmet_visor"]), tint="#eef6ff", mirror=0.16, slant=2.2, rim=0.15, rough=0.0)
    stage.mottle(_material(things["helmet_band"]), "#a8a59c", scale=9.0, detail=6.0, sharp=0.25, rough=0.7)
    stage.mottle(_material(things["helmet_collar"]), "#3b3d40", scale=14.0, detail=5.0, sharp=0.35, rough=0.6)
    stage.glow(_material(things["helmet_lamp"]).name, "#d8f8ff", glows=5.0, lights=False)
    stage.glow(_material(things["helmet_blink"]).name, world.CYAN, glows=6.0, lights=False)
    stage.glow(_material(things["o2_gauge"]).name, world.CYAN, glows=3.0, lights=False)
    out["blink"] = _material(things["helmet_blink"])
    # The readout: words, an arc of little segments either side of them, and the faint light
    # they throw on his chin. All of it hangs from the helmet.
    glow = stage.glow("helmet_readout_glow", world.CYAN, glows=6.0, lights=False)
    r, z = READOUT["radius"], READOUT["z"]
    out["segments"] = _hang(stage, stage.shape("helmet_readout_arc", *_segments(1.0), material=glow), out["helmet"])
    out["words"] = _hang(stage, stage.words("helmet_readout_words", "O2 100", size=0.021, material=glow, font="mono"), out["helmet"])
    out["words"].location, out["words"].rotation_euler = (0.0, -r + 0.004, z + 0.002), (math.radians(90.0 - 25.0), 0.0, 0.0)
    out["chin"] = _hang(stage, stage.lamp(at=(0.0, -0.30, z + 0.02), strength=0.5, colour=world.CYAN, size=0.03, name="helmet_readout_light"), out["helmet"])
    out["chin"].location = (0.0, -0.30, z + 0.03)
    out["glow"] = glow
    # The hose from the pack to the collar is drawn anew each frame, between the two.
    out["hose"] = stage.shape("helmet_hose", *_tube([(0, 0, 0), (0, 0, 0.1)], 0.022), material=_material(things["o2_straps"]))
    return out


def _segments(fill):
    """The readout's arc: little upright bars either side of its words, along the inside of
    the visor, rising a little towards their ends. Only those `fill` of the way out from the
    middle are there."""
    r, z, n = READOUT["radius"], READOUT["z"], READOUT["n"]
    corners, tris = [], []
    for side in (-1, 1):
        for i in range(n):
            if fill < 1.0 and i >= round(fill * n):
                continue
            a = math.radians(side * (READOUT["gap"] + (READOUT["width"] - READOUT["gap"]) * i / (n - 1)))
            u = np.array([math.cos(a), math.sin(a), 0.0])           # along the arc
            at = np.array([r * math.sin(a), -r * math.cos(a), z + 0.012 * (i / (n - 1)) ** 2])
            w, h = 0.0085, 0.016 - 0.005 * i / (n - 1)
            k = len(corners)
            corners += [at - u * w / 2 + [0, 0, -h / 2], at + u * w / 2 + [0, 0, -h / 2], at + u * w / 2 + [0, 0, h / 2], at - u * w / 2 + [0, 0, h / 2]]
            tris += [(k, k + 1, k + 2), (k, k + 2, k + 3)]
    if not tris:
        return np.zeros((3, 3)), np.array([(0, 1, 2)])
    return np.array(corners), np.array(tris)


def _lift(on):
    """How the helmet comes down over his head as `on` goes from 0 to 1: how high above its
    seat it is (metres), and how it is rocked (degrees about x and y). It is lowered from 0.6 m
    above, sticks at his ears about on = 0.6 and is worked from side to side, pops down, and
    seats with a small bounce."""
    if on <= 0.5:
        return 0.6 - 0.12 * fx.smooth(on, 0.0, 0.5), 0.0, 0.0
    if on <= 0.72:
        v = (on - 0.5) / 0.22
        rock = math.sin(math.pi * v)
        return 0.48 - 0.025 * v + 0.006 * math.sin(2 * math.pi * 4 * v) * rock, 3.0 * math.sin(2 * math.pi * 1.5 * v) * rock, 8.0 * math.sin(2 * math.pi * 3 * v) * rock
    if on <= 0.9:
        u = (on - 0.72) / 0.18
        return 0.455 - 0.47 * u * u, 0.0, 0.0
    w = min(1.0, (on - 0.9) / 0.1)
    return -0.015 * (1 - w) * math.cos(3 * math.pi * w), 0.0, 0.0


def wear(stage, helmet, on=1.0, t=0.0):
    """Puts the helmet on Pao's head and the pack on his back, as he is in this frame: call it
    every frame, after he is on the stage. The helmet turns with his head as he nods and turns
    it; the pack goes with his body. `on` is 1 when it is worn; from 0 to 1 it comes down over
    his head from 0.6 m above, sticks at his ears about on = 0.6 (a wobble that a shot can use
    for the squeeze) and seats with a small bounce; at 0 it is not there. `t` only blinks the
    light at the back of it."""
    gone = on <= 0.0 or stage.pao is None
    for key in ("helmet", "pack", "hose"):
        stage.hide(helmet[key], gone)
    if gone:
        return
    high, nod, rock = _lift(min(on, 1.0))
    head = _np(stage.socket("head"))
    put = head @ _moved(*SEAT) @ _moved(0.0, 0.0, high) @ _turn(nod, rock, 0.0)
    helmet["helmet"].matrix_world = _matrix(put)
    body = _np(stage.socket("body"))
    pack = body @ _moved(*ON_BACK) @ _moved(*(-np.asarray(PACK)))
    helmet["pack"].matrix_world = _matrix(pack)
    # The hose: out of the top of the pack, up, over, and into the back of the collar.
    a = (pack @ np.r_[OUTLET, 1.0])[:3]
    b = (put @ np.r_[PORT, 1.0])[:3]
    up = pack[:3, 2]
    back = put[:3, 1]
    stage.shape("helmet_hose", *_tube(_bezier(a, a + up * 0.12, b + back * 0.14, b, 20), 0.022))
    stage.glows(helmet["blink"], 8.0 * fx.pulse(t, every=1.6, on=0.18, soft=0.04))


def visor(stage, helmet, k=1.0, text="O2 100", fill=1.0):
    """The cyan readout inside the lower rim of the visor: how bright it is (0 is off, 1 as
    it should be) and what its words say (capitals, digits and a few marks read best). `fill`
    is how much of its arc is lit, from the middle out: less, as the air runs out."""
    stage.words("helmet_readout_words", text, size=0.021, font="mono")
    stage.shape("helmet_readout_arc", *_segments(fill))
    stage.glows(helmet["glow"], 6.0 * k)
    stage.lit(helmet["chin"], 0.5 * k)
    stage.hide(helmet["segments"], k <= 0.0 or fill <= 0.0)
    stage.hide(helmet["words"], k <= 0.0)
