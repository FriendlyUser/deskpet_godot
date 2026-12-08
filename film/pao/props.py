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

    helmet(stage)                       wear(stage, helmet, on, t), visor(stage, helmet, k, text, fill),
                                        mirror(stage, helmet, towards, flat, k, at)
    capsule(stage)                      carry(stage, capsule, how, t), glow(stage, capsule, k),
                                        frost(stage, capsule, k, at), readout(stage, capsule, k, text)
                                        shoot(stage, capsule) (once), years(stage, capsule, k, count, label) (S06)
    stalk(stage)                        grip(stage, stalk, t), crumble(stage, stalk, t, held)

Each of them sets everything from its arguments and from where Pao is in this frame, and from
nothing else, so that any frame can be rendered by itself, and the frames in any order.

ARMS gives the ways of holding his arms that go with each way of holding a thing: a shot merges
one into his pose (`pose.update(props.ARMS["chest"])`). `squeeze(on, pose)` gives his pose as
the helmet goes on, to go with `wear(on=...)`. Both go into the pose before it is baked.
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


def _hang(thing, under):
    """Hangs something made on the stage from one of the prop's own empties, so that it moves
    with it. Its place is then given in the empty's own terms."""
    thing.parent = under
    thing.matrix_parent_inverse.identity()
    return thing


def _unit(v):
    v = np.asarray(v, float)
    return v / max(float(np.linalg.norm(v)), 1e-9)


def _about(axis, degrees):
    """A 3 x 3 turn about a line through the middle."""
    x, y, z = _unit(axis)
    c, s = math.cos(math.radians(degrees)), math.sin(math.radians(degrees))
    return np.array([[c + x * x * (1 - c), x * y * (1 - c) - z * s, x * z * (1 - c) + y * s],
                     [y * x * (1 - c) + z * s, c + y * y * (1 - c), y * z * (1 - c) - x * s],
                     [z * x * (1 - c) - y * s, z * y * (1 - c) + x * s, c + z * z * (1 - c)]])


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

def _glassy(stage, m, tint="#ffffff", mirror=0.04, slant=5.0, rim=0.0, rim_hue="#cfe6ff", rough=0.02, aim=False, frost=False):
    """Glass for a bubble or a jar, made to read on a dark set. Seen straight on it mirrors
    `mirror` of what is in front of it, and more and more at a slant (`slant`: the higher, the
    later that comes); its far side lets the eye through unmirrored, so a thing seen through it
    is not doubled; light goes through it as if it were not there, so it lights what is inside
    it cleanly; and its edge glows a little (`rim`), as glass catches the light of a room, so
    that its shape is seen even against the dark.

    With `aim`, what it mirrors can be bent, as a cinema bends it: its mirror is turned
    towards a way in the set and made flatter (see `mirror`). The nodes for that are named
    "Aim" (the way, in the set), "Flat" (how much flatter) and "Mirror" (how much it
    mirrors straight on).

    With `frost`, frost can grow over it (see `_frosting`); it starts clear."""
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
    much.name = "Mirror"
    much.operation = "MULTIPLY_ADD"
    much.inputs[1].default_value = 1.0 - mirror
    much.inputs[2].default_value = mirror
    link(edge.outputs["Facing"], curve.inputs[0])
    link(curve.outputs["Value"], much.inputs[0])
    through = nodes.new("ShaderNodeBsdfTransparent")
    through.inputs["Color"].default_value = colour(tint)
    shine = nodes.new("ShaderNodeBsdfGlossy")
    shine.inputs["Roughness"].default_value = rough
    if aim:
        # The mirror's own facing, pulled towards one way: the further it is pulled, the
        # flatter the mirror, and the bigger what is seen in it. Its slant (above) is still
        # the glass's own, so its edge still shines as glass does.
        way = nodes.new("ShaderNodeCombineXYZ")
        way.name = "Aim"
        flat = nodes.new("ShaderNodeValue")
        flat.name = "Flat"
        flat.outputs[0].default_value = 0.0
        pulled = nodes.new("ShaderNodeVectorMath")
        pulled.operation = "SCALE"
        link(way.outputs["Vector"], pulled.inputs[0])
        link(flat.outputs["Value"], pulled.inputs["Scale"])
        both = nodes.new("ShaderNodeVectorMath")
        both.operation = "ADD"
        link(seen.outputs["Normal"], both.inputs[0])
        link(pulled.outputs["Vector"], both.inputs[1])
        unit = nodes.new("ShaderNodeVectorMath")
        unit.operation = "NORMALIZE"
        link(both.outputs["Vector"], unit.inputs[0])
        link(unit.outputs["Vector"], shine.inputs["Normal"])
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
    if frost:
        last = _frosting(nodes, link, last)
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
    if frost:
        _rime(m, 0.0)
    return m


def _frosting(nodes, link, under):
    """Frost on glass, as on Pao's own pod: a white crust of ice, rough and a little bumpy, that
    lets light through it (the seed inside lights it green) and the eye hardly. Where it has
    grown is set by how far a place on the glass is from one point ("Breath", in the glass's
    own measurements) and by a noise, so that it clears from that point outwards with a ragged
    edge: `_rime` moves the edge ("Grown"). It is on the faces that look at us, which on a thin
    jar are the near side and the inside of the far side: two layers, through which the seed is
    a green shadow. The kit has no such material, so it is made here from Blender's nodes."""
    from kit.stage import colour

    def maths(how, a, b=0.0):
        node = nodes.new("ShaderNodeMath")
        node.operation = how
        for socket, x in zip(node.inputs, (a, b)):
            if isinstance(x, float):
                socket.default_value = x
            else:
                link(x, socket)
        return node.outputs[0]

    def noise(at, scale, detail):
        node = nodes.new("ShaderNodeTexNoise")
        node.inputs["Scale"].default_value, node.inputs["Detail"].default_value, node.inputs["Roughness"].default_value = scale, detail, 0.6
        link(at, node.inputs["Vector"])
        return node.outputs["Fac"]

    where = nodes.new("ShaderNodeTexCoord").outputs["Object"]
    far = nodes.new("ShaderNodeVectorMath")
    far.name = "Breath"
    far.operation = "DISTANCE"
    far.inputs[1].default_value = (0.0, -0.06, SEED)
    link(where, far.inputs[0])
    grown = maths("ADD", maths("MULTIPLY", far.outputs["Value"], 3.0), maths("MULTIPLY", noise(where, 45.0, 3.0), 0.4))
    edge = nodes.new("ShaderNodeMapRange")
    edge.name = "Grown"
    link(grown, edge.inputs["Value"])
    # Thicker in some places than in others, finely, as a crust of ice is.
    crust = nodes.new("ShaderNodeMapRange")
    crust.inputs["From Min"].default_value, crust.inputs["From Max"].default_value = 0.35, 0.65
    crust.inputs["To Min"].default_value, crust.inputs["To Max"].default_value = 0.8, 0.97
    fine = noise(where, 160.0, 2.0)
    link(fine, crust.inputs["Value"])
    thick = maths("MULTIPLY", edge.outputs["Result"], crust.outputs["Result"])
    white = nodes.new("ShaderNodeBsdfPrincipled")
    white.inputs["Base Color"].default_value = colour(world.FROST)
    white.inputs["Roughness"].default_value = 0.5
    white.inputs["Sheen Weight"].default_value = 0.3
    bump = nodes.new("ShaderNodeBump")
    bump.inputs["Strength"].default_value = 0.3
    link(fine, bump.inputs["Height"])
    link(bump.outputs["Normal"], white.inputs["Normal"])
    through = nodes.new("ShaderNodeBsdfTranslucent")
    through.inputs["Color"].default_value = colour("#cfe8f4")
    ice = nodes.new("ShaderNodeMixShader")
    ice.inputs["Factor"].default_value = 0.5
    link(white.outputs["BSDF"], ice.inputs[1])
    link(through.outputs["BSDF"], ice.inputs[2])
    over = nodes.new("ShaderNodeMixShader")
    link(thick, over.inputs["Factor"])
    link(under, over.inputs[1])
    link(ice.outputs["Shader"], over.inputs[2])
    return over.outputs["Shader"]


def _rime(m, k):
    """How much of the glass a frosted material (`_frosting`) covers: 1 all of it, 0 none."""
    at = (1.0 - min(1.0, max(0.0, k))) * 1.3 - 0.1
    edge = m.node_tree.nodes["Grown"]
    edge.inputs["From Min"].default_value, edge.inputs["From Max"].default_value = at - 0.04, at + 0.04


# ---------------------------------------------------------------- the helmet

SEAT = (0.0, -0.03, 0.065)          # the middle of the bubble from the middle of his head, in his head's own terms: his face is then in the visor
PACK = (0.0, 0.40, -0.42)           # the middle of the pack in helmet.forma, from the middle of the bubble
ON_BACK = (0.0, 0.335, 0.14)        # and where it goes on him: from the middle of his belly ("body"), in his body's own terms
OUTLET = (0.0, 0.38, -0.165)        # where the hose leaves the pack, in helmet.forma
PORT = (0.0, 0.455, -0.265)         # and where it goes into the collar
READOUT = dict(radius=0.405, z=-0.19, width=44.0, gap=12.0, n=7)   # the readout inside the visor's lower rim: how far out, how high, and its arc of segments either side of the words
MIRROR = 0.2                        # how much the visor mirrors, straight on (more at a slant)
GAZE = (0.0, -0.42, 0.09)           # where on the visor `mirror` puts what it is turned to, from the middle of the bubble: over his brow, so that his eyes show under it
SCRUNCH = (0.7, 0.6)                # his lids as the helmet squeezes him: upper down and lower up, so far that they cross, as eyes screwed shut do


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
    out["mirror"] = _glassy(stage, _material(things["helmet_visor"]), tint="#eef6ff", mirror=MIRROR, slant=2.2, rim=0.15, rough=0.0, aim=True)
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
    out["segments"] = _hang(stage.shape("helmet_readout_arc", *_segments(1.0), material=glow), out["helmet"])
    out["words"] = _hang(stage.words("helmet_readout_words", "O2 100", size=0.021, material=glow, font="mono"), out["helmet"])
    out["words"].location, out["words"].rotation_euler = (0.0, -r + 0.004, z + 0.002), (math.radians(90.0 - 25.0), 0.0, 0.0)
    out["chin"] = _hang(stage.lamp(at=(0.0, 0.0, 0.0), strength=0.15, colour=world.CYAN, size=0.06, name="helmet_readout_light"), out["helmet"])
    out["chin"].location = (0.0, -r + 0.02, z - 0.01)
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
    above, sticks on his ears from on = 0.5 to 0.72 and is worked from side to side, pops
    down, and seats with a small bounce. While it sticks its collar sits on the tops of his
    ears, which are 0.33 m above the middle of his head (0.31 squashed, as `squeeze` squashes
    him), so that they are seen under it, holding it up: lower, the collar hides them, and he
    looks as if he had none."""
    if on <= 0.5:
        return 0.6 - 0.035 * fx.smooth(on, 0.0, 0.5), 0.0, 0.0
    if on <= 0.72:
        v = (on - 0.5) / 0.22
        rock = math.sin(math.pi * v)
        return 0.565 - 0.015 * v + 0.006 * math.sin(2 * math.pi * 4 * v) * rock, 3.0 * math.sin(2 * math.pi * 1.5 * v) * rock, 8.0 * math.sin(2 * math.pi * 3 * v) * rock
    if on <= 0.9:
        u = (on - 0.72) / 0.18
        return 0.55 - 0.565 * u * u, 0.0, 0.0
    w = min(1.0, (on - 0.9) / 0.1)
    return -0.015 * (1 - w) * math.cos(3 * math.pi * w), 0.0, 0.0


def wear(stage, helmet, on=1.0, t=0.0):
    """Puts the helmet on Pao's head and the pack on his back, as he is in this frame: call it
    every frame, after he is on the stage. The helmet turns with his head as he nods and turns
    it; the pack goes with his body. `on` is 1 when it is worn; from 0 to 1 it comes down over
    his head from 0.6 m above, sticks on his ears from on = 0.5 to 0.72 and is worked from side
    to side, pops down at 0.72 and seats with a small bounce at 0.9; at 0 it is not there.
    `squeeze(on, pose)` gives his pose to go with it. `t` only blinks the light at the back of
    it."""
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


def squeeze(on, pose=None):
    """Pao's own part in putting the helmet on, for his pose in the frame where `wear` has
    `on`. While the collar sticks at his ears his head is squashed under it, rolls and nods
    with it as it is worked from side to side, and his eyes are screwed shut; as it pops down
    he is stretched, his eyes fly open and his ears shake; it lands with a small squash; and
    by on = 1 he is himself again. (His ears are round lumps that only tip, and tipped they
    look much the same, so they cannot be bent under the collar: the squeeze is told by his
    head and his face, and by the collar sitting on his ears.)

    Gives a copy of `pose` with all this put into it: squash, roll and nod added, eyes shut at
    least so far, mouth open at least so far as he gasps, ears tipped. Put it into the frame's
    pose before the frame is baked: the mesh is made from it. Outside on = 0.36 to 1 it changes
    nothing, so a shot may call it on every frame."""
    out = dict(pose or {})
    if on <= 0.36 or on >= 1.0:
        return out
    _, nod, rock = _lift(on)
    press = fx.smooth(on, 0.36, 0.14) * (1.0 - fx.smooth(on, 0.72, 0.04))
    v = min(max((on - 0.5) / 0.22, 0.0), 1.0)
    bob = 0.006 * math.sin(2 * math.pi * 4 * v) * math.sin(math.pi * v)    # as `_lift` bobs it
    # Squashed while it is pressed on him, more as it bobs down; stretched as it slides past
    # his ears; squashed again as it lands, with the bounce it lands with.
    squash = (0.07 - 5.0 * bob) * press - 0.06 * math.sin(math.pi * min(max((on - 0.72) / 0.14, 0.0), 1.0)) ** 2
    if on < 0.9:
        squash += 0.05 * fx.smooth(on, 0.85, 0.05)
    else:
        k = (on - 0.9) / 0.1
        squash += 0.05 * (1.0 - k) * math.cos(3 * math.pi * k)
    after = min(max((on - 0.74) / 0.26, 0.0), 1.0)                          # from the pop to the end
    shake = 16.0 * (1.0 - after) ** 2 * math.sin(2 * math.pi * 3.5 * after)
    gasp = math.sin(math.pi * min(max((on - 0.72) / 0.16, 0.0), 1.0)) ** 2

    def add(key, by, rest=0.0):
        if by:
            out[key] = out.get(key, rest) + by
    add("head_squash", squash)
    add("head_tilt", 0.5 * rock)
    add("head_nod", 0.5 * nod)
    add("pupil", -0.25 * gasp, 1.0)
    if press > 0.0:
        (lu, ll), (ru, rl) = out.get("eyes", ((0.0, 0.0), (0.0, 0.0)))
        u, l = SCRUNCH[0] * press, SCRUNCH[1] * press
        out["eyes"] = ((max(lu, u), max(ll, l)), (max(ru, u), max(rl, l)))
    if gasp > 0.0:
        out["mouth"] = max(out.get("mouth", 0.0), 0.3 * gasp)
    (lo, lb), (ro, rb) = out.get("ears", ((0.0, 0.0), (0.0, 0.0)))
    back = 25.0 * press
    if back or shake:
        out["ears"] = ((lo, lb + back + shake), (ro, rb + back - shake))
    return out


def mirror(stage, helmet, towards=None, flat=0.9, k=0.28, at=GAZE):
    """What the visor mirrors over his face, cheated as a cinema cheats it. The visor is a
    round mirror, and a round mirror makes all it shows small: the Earth in it would be a dot
    on his nose. Given `towards`, a way in the set (sky.EARTH), the visor is turned so that the
    camera sees what lies that way over his brow, and flattened so that it is seen big:
    `flat` 0 is the true round visor, 0.9 shows the Earth about half as big as it is in the
    sky, 1 as big. `k` is how much it mirrors straight on (MIRROR is the glass's own); more at
    a slant, as glass does. His eyes are still seen through it. `at` is the place on the
    visor where it is seen, from the middle of the bubble (x to our right as he faces us, -y
    forwards, z up): (0.12, -0.4, 0.06) puts it over the eye on our right.

    Call it every frame, after `wear` and after the camera is placed (a shot's tick comes
    after its camera): it turns the mirror for where the camera is. With `towards` None the
    visor is its true self again. If the way is behind him, as the camera sees him, nothing
    can be mirrored from there, and the visor is left true."""
    m = helmet["mirror"]
    nodes = m.node_tree.nodes
    nodes["Mirror"].inputs[1].default_value = 1.0 - (MIRROR if towards is None else k)
    nodes["Mirror"].inputs[2].default_value = MIRROR if towards is None else k
    if towards is None or stage.eye is None:
        nodes["Flat"].outputs[0].default_value = 0.0
        return
    put = _np(helmet["helmet"].matrix_world)
    gaze = (put @ np.r_[at, 1.0])[:3]
    eye = np.asarray(stage.eye.matrix_world.translation, float)
    seen = _unit(gaze - eye)
    way = _unit(towards)
    # The mirror that sends a look from the camera to the visor on towards `way` faces half
    # way between the two, back towards the camera.
    face = way - seen
    if np.linalg.norm(face) < 0.3 or face @ put[:3, 1] > 0.3:
        nodes["Flat"].outputs[0].default_value = 0.0
        return
    face = _unit(face)
    nodes["Aim"].inputs[0].default_value, nodes["Aim"].inputs[1].default_value, nodes["Aim"].inputs[2].default_value = (float(v) for v in face)
    f = min(max(flat, 0.0), 0.995)
    nodes["Flat"].outputs[0].default_value = f / (1.0 - f)


def visor(stage, helmet, k=1.0, text="O2 100", fill=1.0):
    """The cyan readout inside the lower rim of the visor: how bright it is (0 is off, 1 as
    it should be) and what its words say (capitals, digits and a few marks read best). `fill`
    is how much of its arc is lit, from the middle out: less, as the air runs out."""
    stage.words("helmet_readout_words", text, size=0.021, font="mono")
    stage.shape("helmet_readout_arc", *_segments(fill))
    stage.glows(helmet["glow"], 6.0 * k)
    stage.lit(helmet["chin"], 0.15 * k)
    stage.hide(helmet["segments"], k <= 0.0 or fill <= 0.0)
    stage.hide(helmet["words"], k <= 0.0)


# ---------------------------------------------------------------- the seed in its capsule

GRIP = 0.16                         # how high up the jar a paw holds it (its foot is 0)
RING = 0.307                        # how high its ring is, by which it is carried in his mouth
SEED = 0.15                         # how high the middle of the seed is
RG = 0.06                           # how far out its glass is
GLOW = 1.1                          # how strongly its skin glows, at glow(k=1)
LAMP = 0.035                        # and its lamp, in watts: enough to light the jar and the paws round it, and to put a green touch on his face when he holds it close
STRIP = (0.0828, 0.0042, 0.0078)    # the cyan strip round its foot: how far out, and from how high to how high
WINDOW = (0.0752, 0.0345, 0.0555, 44.0)   # the readout's dark window on the collar: how far out, from how high to how high, and how many degrees round
READOUT_GLOWS = 2.5                 # how strongly the strip and the readout glow, at readout(k=1): under the seed, which is the one bright colour in it


def capsule(stage):
    """Brings the seed capsule to the stage, with its materials and the seed's own light, and
    gives a handle: its objects by name, and "capsule", the empty that moves it (a shot that
    wants it on a shelf places that itself). Its glass starts clear (`frost` frosts it), and its
    strip and readout lit (`readout`)."""
    things = _named(stage.bring(sets.made("pao/props/capsule.forma")))
    out = dict(things)
    out["capsule"] = things["seed_capsule"]
    out["capsule"].parent = None
    out["glass"] = _glassy(stage, _material(things["capsule_glass"]), tint="#f2fbf6", mirror=0.05, slant=4.0, rim=0.6, rim_hue="#d8f5e6", frost=True)
    out["glass_thing"] = things["capsule_glass"]
    stage.mottle(_material(things["capsule_base"]), "#6e6a60", scale=40.0, detail=6.0, sharp=0.3, rough=0.6)
    stage.mottle(_material(things["capsule_tag"]), "#a89a78", scale=60.0, detail=4.0, sharp=0.2)
    # The seed glows a little: its skin gives off green light that the camera sees, and a small
    # lamp in the middle of it gives the light that falls on the jar, the cradle and the paws
    # that hold it. The seed casts no shadow, or it would put its own lamp out.
    out["skin"] = _material(things["seed"])
    stage.mottle(out["skin"], "#2f7a34", scale=90.0, detail=5.0, sharp=0.4)
    _kernel(out["skin"])
    stage.glows(out["skin"], GLOW, world.GREEN)
    stage.paint(_material(things["seed_seam"]).name, "#123d18", rough=0.6)
    for key in ("seed", "seed_seam"):
        things[key].visible_shadow = False
    out["light"] = _hang(stage.lamp(at=(0.0, 0.0, 0.0), strength=LAMP, colour=world.GREEN, size=0.03, name="capsule_seed_light"), out["capsule"])
    out["light"].location = (0.0, 0.0, SEED)
    # It is a tiny twin of his pod: a thin cyan strip round its foot, and a readout on its
    # collar, on the side that faces him as he holds it, frozen at the pod's own count. They
    # light nothing: they are too small to.
    glow = stage.glow("capsule_readout_glow", world.CYAN, glows=READOUT_GLOWS, lights=False)
    out["readout_glow"] = glow
    out["strip"] = _hang(stage.shape("capsule_strip", *_band(STRIP[0], STRIP[1], STRIP[2]), material=glow), out["capsule"])
    out["window"] = _hang(stage.shape("capsule_window", *_band(WINDOW[0], WINDOW[1], WINDOW[2], WINDOW[3]),
                                      material=stage.paint("capsule_window", "#0b1216", rough=0.25)), out["capsule"])
    out["words"] = _hang(stage.words("capsule_readout_words", "5000 Y", size=0.0095, material=glow, font="mono"), out["capsule"])
    out["words"].location = (0.0, WINDOW[0] + 0.0012, 0.5 * (WINDOW[1] + WINDOW[2]))
    out["words"].rotation_euler = (math.radians(90.0), 0.0, math.radians(180.0))
    return out


def _band(radius, low, high, wide=360.0, n=48):
    """A band round the capsule's upright middle line, facing out: `wide` degrees of it, centred
    on +y (the side that faces Pao as he holds it), from `low` to `high` up."""
    a = math.radians(90.0) + np.radians(np.linspace(-wide / 2, wide / 2, n + 1))
    if wide >= 360.0:
        a = a[:-1]
    ring = np.stack([radius * np.cos(a), radius * np.sin(a)], axis=1)
    m = len(ring)
    corners = np.concatenate([np.c_[ring, np.full(m, low)], np.c_[ring, np.full(m, high)]])
    tris = []
    for i in range(n):
        j = (i + 1) % m
        tris += [(i, j, m + j), (i, m + j, m + i)]
    return corners, np.array(tris)


def _kernel(m):
    """The seed's skin, lit from within: its glow is strongest where we look straight into it
    and fades towards its edges, so that it is seen as a round thing, a bead with a light in
    it, not as a flat green shape. The glow is a node named "Glow" (stage.glows works on it),
    added to the skin as the set lights it."""
    from kit.stage import colour
    tree = m.node_tree
    nodes, link = tree.nodes, tree.links.new
    bsdf = nodes["Principled BSDF"]
    bsdf.inputs["Emission Strength"].default_value = 0.0
    out = next(n for n in nodes if n.bl_idname == "ShaderNodeOutputMaterial")
    edge = nodes.new("ShaderNodeLayerWeight")
    edge.inputs["Blend"].default_value = 0.35
    core = nodes.new("ShaderNodeMapRange")                 # facing us 1, at its edge a fifth of that
    core.inputs["To Min"].default_value, core.inputs["To Max"].default_value = 1.0, 0.2
    link(edge.outputs["Facing"], core.inputs["Value"])
    tint = nodes.new("ShaderNodeMix")
    tint.data_type, tint.blend_type = "RGBA", "MULTIPLY"
    tint.inputs["Factor"].default_value = 1.0
    tint.inputs["A"].default_value = colour(world.GREEN)
    link(core.outputs["Result"], tint.inputs["B"])
    shine = nodes.new("ShaderNodeEmission")
    shine.name = "Glow"
    link(tint.outputs["Result"], shine.inputs["Color"])
    both = nodes.new("ShaderNodeAddShader")
    link(bsdf.outputs["BSDF"], both.inputs[0])
    link(shine.outputs["Emission"], both.inputs[1])
    link(both.outputs["Shader"], out.inputs["Surface"])
    m.cycles.emission_sampling = "NONE"                    # its lamp gives its light: the skin is only seen


def _way(stage, name):
    """One of Pao's "palm_way" sockets: the way a paw faces, in the set."""
    way = np.asarray(stage.take[name], float)
    return _np(stage.pao.matrix_world)[:3, :3] @ way


def carry(stage, capsule, how="chest", t=0.0):
    """Puts the capsule where Pao holds it, as he is in this frame: call it every frame, after
    he is on the stage, with his arms as ARMS[how] has them.

        "chest"           hugged to his chest, between his paws
        "paw_r", "paw_l"  upright in one paw (r is the one on our right as he faces us)
        "up"              held up before him in both paws, to look at
        "mouth"           hanging from his mouth by its ring, as he climbs: his paws are free

    `t` swings it a little as it hangs from his mouth. With no Pao on the stage it is not
    there."""
    root = capsule["capsule"]
    if stage.pao is None:
        stage.hide(root, True)
        return
    body = _np(stage.socket("body"))
    upright = np.eye(4)
    upright[:3, :3] = body[:3, :3]
    if how in ("chest", "up"):
        middle = 0.5 * (_np(stage.socket("palm_l"))[:3, 3] + _np(stage.socket("palm_r"))[:3, 3])
        put = _moved(*middle) @ upright @ _moved(0.0, 0.0, -GRIP)
    elif how in ("paw_r", "paw_l"):
        side = how[-1]
        palm = _np(stage.socket("palm_" + side))[:3, 3]
        centre = palm + _way(stage, "palm_way_" + side) * 0.07
        put = _moved(*centre) @ upright @ _moved(0.0, 0.0, -GRIP)
    elif how == "mouth":
        lips = _np(stage.socket("lips"))[:3, 3]
        facing = np.eye(4)
        facing[:3, :3] = _np(stage.pao.matrix_world)[:3, :3]
        swing = 4.0 * math.sin(2 * math.pi * 0.9 * t)
        put = _moved(*lips) @ facing @ _moved(0.0, -0.012, 0.0) @ _turn(swing, 0.6 * swing, 0.0) @ _moved(0.0, 0.0, -RING)
    else:
        raise KeyError("carry how? chest, paw_r, paw_l, up or mouth, not %r" % (how,))
    root.matrix_world = _matrix(put)
    stage.hide(root, False)


def frost(stage, capsule, k=1.0, at=None):
    """Frost on the capsule's glass, as on Pao's own pod: 1 white all over, so that the seed is
    only a green glow inside it; 0 clear (as it is when brought). Between, it has gone first
    from the part of the glass nearest `at`, a place in the set (his breath), and last from the
    far side, with a ragged edge: from 1 to 0 in twelve frames, it clears as the pod's lid did.
    Without `at` it is his lips if he is on the stage, or else the front of the jar. Call it
    every frame after `carry`, or after a shot has placed the capsule."""
    _rime(capsule["glass"], k)
    if at is None and stage.pao is not None:
        at = _np(stage.socket("lips"))[:3, 3]
    breath = np.array([0.0, -RG, SEED])
    if at is not None:
        thing = capsule["glass_thing"]
        put = _np(capsule["capsule"].matrix_world) @ _np(thing.matrix_parent_inverse) @ _np(thing.matrix_basis)
        p = (np.linalg.inv(put) @ np.r_[np.asarray(at, float), 1.0])[:3]
        # The glass nearest it: what is far off breathes on the near side, not on all of it.
        side = p[:2] if np.hypot(*p[:2]) > 1e-6 else np.array([0.0, -1.0])
        breath = np.r_[_unit(side) * RG, min(max(p[2], 0.05), 0.27)]
    capsule["glass"].node_tree.nodes["Breath"].inputs[1].default_value = tuple(float(v) for v in breath)


def readout(stage, capsule, k=1.0, text="5000 Y"):
    """The capsule's cyan strip and its readout: how bright (0 off, 1 as they should be) and
    what the readout says (six letters fill its window; capitals, digits and spaces)."""
    stage.words("capsule_readout_words", text, size=0.0095, font="mono")
    stage.glows(capsule["readout_glow"], READOUT_GLOWS * k)
    for key in ("strip", "words"):
        stage.hide(capsule[key], k <= 0.0)


def glow(stage, capsule, k=1.0):
    """How strongly the seed glows: 1 as it should, 0 not at all, more when it matters most
    (up to about 2)."""
    stage.glows(capsule["skin"], GLOW * k)
    stage.lit(capsule["light"], LAMP * k)


# The seed has woken a little under the glass (S05 on): a green shoot from its point, with one
# bamboo node ring round its stem and a curl at its top.
SHOOT_TIP = 0.195                   # where the shoot leaves the seed's point, how high up the jar
SHOOT_R = 0.0022                    # how thick its stem is (its radius)
NODE = (0.211, 0.0031, 0.0012)      # its node ring: how high, how far out, and how thick
CURL = (0.0105, 0.0032, 1.3)        # the curl at its top: how wide it starts, how tight it ends, and how many turns


def _tapered(points, r0, r1, around=8):
    """A round tube through some places, `r0` thick at its start and `r1` at its end."""
    corners, tris = _tube(points, 1.0, around)
    points = np.asarray(points, float)
    r = np.linspace(r0, r1, len(points))
    corners = (points[:, None, :] + (corners.reshape(len(points), around, 3) - points[:, None, :]) * r[:, None, None]).reshape(-1, 3)
    return corners, tris


def shoot(stage, capsule):
    """The seed's shoot: three small solids, a stem from its point, a node ring round the stem,
    and a curl at its top that turns over towards the capsule's +x. Made once, in a shot's
    dress; they hang from the capsule's empty, so they go where it goes. The stem and the curl
    wear the seed's own skin, so they glow as it does (`glow`); the ring is the darker green of
    its seam, so that it reads as a node. Gives the three (they are also capsule["shoot"])."""
    tip = SHOOT_TIP + 0.031
    stem = _bezier(np.array([0.0, 0.0, SHOOT_TIP]), np.array([-0.0025, 0.0, SHOOT_TIP + 0.011]),
                   np.array([0.0035, 0.0, SHOOT_TIP + 0.021]), np.array([0.0015, 0.0, tip]), 12)
    r0, r1, turns = CURL
    a = np.linspace(0.0, 2 * math.pi * turns, 40)
    r = r0 * (r1 / r0) ** (a / a[-1])
    middle = np.array([0.0015 + r0, 0.0, tip])
    curl = middle + np.stack([-r * np.cos(a), np.zeros_like(a), r * np.sin(a)], axis=1)
    ring = np.array([[NODE[1] * math.cos(b), NODE[1] * math.sin(b), NODE[0]] for b in np.linspace(0, 2 * math.pi, 17)])
    skin, seam = capsule["skin"], _material(capsule["seed_seam"])
    out = []
    for name, (corners, tris), material in (("seed_shoot_stem", _tapered(stem, SHOOT_R, SHOOT_R * 0.85), skin),
                                            ("seed_shoot_curl", _tapered(curl, SHOOT_R * 0.85, 0.0008), skin),
                                            ("seed_shoot_node", _tube(ring, NODE[2], 8), seam)):
        thing = stage.shape(name, corners, tris, material=material)
        thing.visible_shadow = False
        out.append(_hang(thing, capsule["capsule"]))
    capsule["shoot"] = out
    return out


# The big readout, for the insert S06 alone: a second screen, larger than the window on the
# collar, laid out as the pod's is in S01: a label over a big count, three lights under them.
YEARS_SCREEN = (0.084, 0.052)       # how wide and how tall its screen is
YEARS_CASE = (0.006, 0.014, 0.012)  # its case round the screen: the rim at the top and sides, the chin under it, and how deep
YEARS_TEXT = ((0.0143, 0.0064), (-0.0051, 0.033))   # each line, label then count: how far up from the screen's middle, and how tall (the pod's, for its size)
YEARS_GLOWS = (5.0, 0.15, 8.0)      # how brightly its letters, its screen and its lights glow at years(k=1), as the pod's do while it is alight
YEARS_LIGHTS = ((-0.26, -0.21, -0.16), 0.011, 0.33)   # the pod's three lights (cryopod.forma): how far across from its readout's middle, how big, and half its readout's width; these are as the pod's, for their size


def _box(low, high):
    """Corners and triangles of a box, its faces turned outwards."""
    corners = np.array([[(low, high)[i][0], (low, high)[j][1], (low, high)[k][2]] for i in (0, 1) for j in (0, 1) for k in (0, 1)], float)
    quads = ((0, 1, 3, 2), (4, 6, 7, 5), (0, 4, 5, 1), (2, 3, 7, 6), (0, 2, 6, 4), (1, 5, 7, 3))
    return corners, _outwards(corners, [t for a, b, c, d in quads for t in ((a, b, c), (a, c, d))], corners.mean(axis=0))


def _outwards(corners, tris, middle):
    """Triangles turned so that each faces away from a middle."""
    out = []
    for a, b, c in tris:
        n = np.cross(corners[b] - corners[a], corners[c] - corners[a])
        out.append((a, b, c) if n @ (corners[a] + corners[b] + corners[c] - 3 * middle) >= 0 else (a, c, b))
    return np.array(out)


def years(stage, capsule, k=1.0, count="5,000", label="YEARS ASLEEP"):
    """The big readout: a dark case with a screen in it, a label over a count of years (as the
    pod's readout has them in S01) and three cyan lights under them, at its left. `k` is how bright (0 off,
    1 as the pod's). Made the first time it is called, in a shot's dress; then it changes what
    it says. It stands on the capsule's foot, on the side that faces Pao, turned a little to his
    right; a shot that wants it elsewhere in its picture (brought close, as S01 brought the
    pod's) moves capsule["years"], its case, which the rest hang from. Its front faces the
    case's own -y. Gives the case."""
    sw, sh = YEARS_SCREEN[0] / 2, YEARS_SCREEN[1] / 2
    rim, chin, deep = YEARS_CASE
    if "years" not in capsule:
        case = stage.shape("capsule_years_case", *_box((-sw - rim, 0.0, -sh - chin), (sw + rim, deep, sh + rim)),
                           material=stage.paint("capsule_years_case", "#1a1f23", rough=0.45, metal=0.5))
        _hang(case, capsule["capsule"])
        # On the foot, leaning back against the collar, its chin on the plate.
        case.matrix_basis = _matrix(_turn(0.0, 0.0, 180.0 + 40.0) @ _moved(0.0, -0.105, 0.012 + sh + chin) @ _turn(-15.0, 0.0, 0.0))
        screen = stage.shape("capsule_years_screen", [[-sw, -0.0005, -sh], [sw, -0.0005, -sh], [sw, -0.0005, sh], [-sw, -0.0005, sh]],
                             [[0, 1, 2], [0, 2, 3]], material=stage.glow("capsule_years_screen", "#0b5a6c", YEARS_GLOWS[1], lights=False))
        ring = np.linspace(0, 2 * math.pi, 13)[:-1]
        dots, tris = [], []
        across, big, half = YEARS_LIGHTS
        scale = (sw + rim) / half
        for i, x in enumerate(np.array(across) * scale):
            middle = np.array([x, -0.0006, -sh - chin / 2])
            dots += [middle] + [middle + big * scale * np.array([math.cos(a), 0.0, math.sin(a)]) for a in ring]
            base = i * 13
            tris += [(base, base + 1 + j, base + 1 + (j + 1) % 12) for j in range(12)]
        dots = np.array(dots)
        lights = stage.shape("capsule_years_lights", dots, _outwards(dots, tris, np.array([0.0, 1.0, -sh - chin / 2])),
                             material=stage.glow("capsule_years_led", world.CYAN, YEARS_GLOWS[2], lights=False))
        text = stage.glow("capsule_years_text", "#8ff6ff", YEARS_GLOWS[0], lights=False)
        lines = [stage.words("capsule_years_" + name, "", size=size, material=text, font="mono") for name, (_, size) in zip(("label", "count"), YEARS_TEXT)]
        for thing, (up, _) in zip(lines, YEARS_TEXT):
            thing.location, thing.rotation_euler = (0.0, -0.0012, up), (math.radians(90.0), 0.0, 0.0)
        for thing in (screen, lights, *lines):
            thing.visible_shadow = False
            _hang(thing, case)
        capsule["years"] = case
    for name, text, (_, size) in zip(("label", "count"), (label, count), YEARS_TEXT):
        stage.words("capsule_years_" + name, text, size=size)
    for name, full in zip(("capsule_years_text", "capsule_years_screen", "capsule_years_led"), YEARS_GLOWS):
        stage.glows(name, full * k)
    stage.hide(capsule["years"], k <= 0.0)
    return capsule["years"]


# ---------------------------------------------------------------- the stalk of dead bamboo

STALK = 1.6                         # how long it is, from its foot to its broken top
PIECE = 0.14                        # how long a piece is in stalk.forma, before each is stretched to its own length
OVER = 0.25                         # how far its top reaches past his upper paw, or past his mouth
BITE = (0.03, 0.075)                # where the middle of the stalk is as he bites it: so far in front of his lips, and so far under them, so that his open mouth is on top of it
DOWN = 0.075                        # how high a fallen piece's middle is when it first touches the ground
CHALK = "#ebe6d8"                   # what it falls to: powder
CRUMB = "#ddd6c4"                   # and crumbs and chips of its shell, a little nearer its own bone
SETTLED = 2.5                       # by now, after it breaks, all of it is on the ground


def stalk(stage):
    """Brings the stalk to the stage and gives a handle: its objects by name, "stalk" (the
    empty that moves it whole: a shot that wants it lying somewhere places that itself), and
    "pieces", its twelve pieces from the foot to the broken top."""
    things = _named(stage.bring(sets.made("pao/props/stalk.forma")))
    out = dict(things)
    root = out["stalk"] = things["stalk"]
    root.parent = None
    root.matrix_world = _matrix(np.eye(4))
    # Each piece hangs straight from the empty, and its place in the empty's terms is kept:
    # whole, that is where it is.
    out["pieces"], out["rest"] = [], []
    for i in range(12):
        piece = things["stalk_piece_%d" % i]
        rest = _np(piece.matrix_parent_inverse) @ _np(piece.matrix_basis)
        piece.matrix_parent_inverse.identity()
        piece.matrix_basis = _matrix(rest)
        out["pieces"].append(piece)
        out["rest"].append(rest)
    # Bone-white, with grey streaks along it, as dead cane weathers; the pieces are one mesh,
    # so each is given its own streaks.
    bone = out["bone"] = _material(out["pieces"][0])
    stage.paint(bone.name, world.BONE, rough=0.85)
    stage.mottle(bone, "#9f9887", scale=7.0, detail=6.0, stretch=(1.0, 1.0, 7.0), sharp=0.3, rough=1.0)
    _each_its_own(bone)
    # What it falls to: powder in soft round puffs, so that a cloud of it is a cloud and not a
    # heap of grains; crumbs and chips of its shell; and the little that sifts from his paws as
    # he holds it. Made now, and moved by grip and crumble.
    out["chalk"] = _chalky(stage.paint("stalk_chalk", CHALK, rough=1.0), CHALK, see=0.3, soft=True)
    out["haze"] = _chalky(stage.paint("stalk_haze", CHALK, rough=1.0), CHALK, see=0.13, soft=True)
    out["crumbs"] = _chalky(stage.paint("stalk_crumbs", CRUMB, rough=1.0), CRUMB)
    for name, material in (("stalk_dust", out["chalk"]), ("stalk_haze", out["haze"]), ("stalk_chips", out["crumbs"]), ("stalk_sift", out["crumbs"])):
        out[name] = _motes(stage, name, np.zeros((1, 3)), 0.001, material=material, round_=name in ("stalk_dust", "stalk_haze"))
        stage.hide(out[name], True)
    # A cloud is many veils deep, and a ray that runs out of veils to pass is black: the dust
    # would turn to soot where it is thickest.
    stage.scene.cycles.transparent_max_bounces = max(stage.scene.cycles.transparent_max_bounces, 32)
    return out


def _chalky(m, hue, glow=0.25, see=1.0, soft=False):
    """Chalk: dull, and lit on whichever side the light comes from, as a mote of dust is, so
    that a cloud of it is pale all over rather than a heap of grains with dark sides. It is lit
    by the set; `glow` is a little light of its own that only the camera sees (it lights
    nothing), for the light that a cloud of dust scatters about inside itself, so that motes
    in a shadow are grey, not black (a shot may change it: stage.glows(stalk["chalk"], 0.1)).
    `see` under 1 lets the eye through each mote, so that motes build up into a veil; `soft`
    lets more through towards a round mote's edge (see _motes), so that each is a soft puff."""
    from kit.stage import colour
    tree = m.node_tree
    tree.nodes.clear()
    nodes, link = tree.nodes, tree.links.new
    out = nodes.new("ShaderNodeOutputMaterial")
    face = nodes.new("ShaderNodeBsdfDiffuse")
    face.inputs["Color"].default_value = colour(hue)
    through = nodes.new("ShaderNodeBsdfTranslucent")
    through.inputs["Color"].default_value = colour(hue)
    both = nodes.new("ShaderNodeAddShader")
    link(face.outputs["BSDF"], both.inputs[0])
    link(through.outputs["BSDF"], both.inputs[1])
    shine = nodes.new("ShaderNodeEmission")
    shine.name = "Glow"
    shine.inputs["Color"].default_value = colour(hue)
    shine.inputs["Strength"].default_value = glow
    dark = nodes.new("ShaderNodeEmission")
    dark.inputs["Strength"].default_value = 0.0
    seen = nodes.new("ShaderNodeMixShader")
    link(nodes.new("ShaderNodeLightPath").outputs["Is Camera Ray"], seen.inputs["Factor"])
    link(dark.outputs["Emission"], seen.inputs[1])
    link(shine.outputs["Emission"], seen.inputs[2])
    total = nodes.new("ShaderNodeAddShader")
    link(both.outputs["Shader"], total.inputs[0])
    link(seen.outputs["Shader"], total.inputs[1])
    veil = nodes.new("ShaderNodeMixShader")
    if soft:
        edge = nodes.new("ShaderNodeLayerWeight")
        edge.inputs["Blend"].default_value = 0.5
        inner = nodes.new("ShaderNodeMath")
        inner.operation = "SUBTRACT"
        inner.inputs[0].default_value = 1.0
        link(edge.outputs["Facing"], inner.inputs[1])
        fall = nodes.new("ShaderNodeMath")
        fall.operation = "POWER"
        fall.inputs[1].default_value = 2.0
        link(inner.outputs["Value"], fall.inputs[0])
        much = nodes.new("ShaderNodeMath")
        much.operation = "MULTIPLY"
        much.inputs[1].default_value = see
        link(fall.outputs["Value"], much.inputs[0])
        link(much.outputs["Value"], veil.inputs["Factor"])
    else:
        veil.inputs["Factor"].default_value = see
    link(nodes.new("ShaderNodeBsdfTransparent").outputs["BSDF"], veil.inputs[1])
    link(total.outputs["Shader"], veil.inputs[2])
    link(veil.outputs["Shader"], out.inputs["Surface"])
    return m


_BALL = np.array([[1, 0, 0], [-1, 0, 0], [0, 1, 0], [0, -1, 0], [0, 0, 1], [0, 0, -1]], np.float32) * 0.5
_BALL_FACES = np.array([[0, 2, 4], [2, 1, 4], [1, 3, 4], [3, 0, 4], [2, 0, 5], [1, 2, 5], [3, 1, 5], [0, 3, 5]], np.int32)
_CHIP = np.array([[1, 1, 1], [1, -1, -1], [-1, 1, -1], [-1, -1, 1]], np.float32) * 0.5
_CHIP_FACES = np.array([[0, 1, 2], [0, 3, 1], [0, 2, 3], [1, 3, 2]], np.int32)


def _motes(stage, name, at, size, turn=None, squash=None, material=None, round_=False):
    """Motes as stage.motes makes them, with two things more: `squash` (n,) flattens each
    one (1 as it is, 0.3 lying flat: dust that has come down), and with `round_` each is a
    small eight-sided ball whose surface faces out from its middle all round, so that a
    material can fade it towards its edge (see _chalky) and it is seen as a soft round puff."""
    at = np.asarray(at, np.float32).reshape(-1, 3)
    n = len(at)
    size = np.broadcast_to(np.asarray(size, np.float32), (n,))
    flat = np.ones(n, np.float32) if squash is None else np.broadcast_to(np.asarray(squash, np.float32), (n,))
    shape, faces = (_BALL, _BALL_FACES) if round_ else (_CHIP, _CHIP_FACES)
    k = len(shape)
    if turn is not None and not round_:
        a = np.radians(np.broadcast_to(np.asarray(turn, np.float32), (n,)))
        c, s = np.cos(a)[:, None], np.sin(a)[:, None]
        x, y, z = shape[:, 0], shape[:, 1], shape[:, 2]
        x1, y1 = c * x - s * y, s * x + c * y
        y2, z2 = c * y1 - s * z, s * y1 + c * z
        spun = np.stack([x1, y2, z2], axis=2)
    else:
        spun = np.broadcast_to(shape, (n, k, 3)).copy()
    spun = spun * size[:, None, None]
    spun[:, :, 2] *= flat[:, None]
    corners = (at[:, None, :] + spun).reshape(-1, 3)
    triangles = (np.arange(n, dtype=np.int32)[:, None, None] * k + faces[None]).reshape(-1, 3)
    if round_:
        ways = np.broadcast_to(shape / 0.5, (n, k, 3)).reshape(-1, 3)
        return stage.shape(name, corners, triangles, normals=ways, material=material)
    return stage.shape(name, corners, triangles, material=material, flat=True)


def _each_its_own(m):
    """Moves a mottle's pattern by a different amount on each thing that wears the material,
    so that pieces made from one mesh are not all marked alike."""
    tree = m.node_tree
    info = tree.nodes.new("ShaderNodeObjectInfo")
    far = tree.nodes.new("ShaderNodeVectorMath")
    far.operation = "SCALE"
    far.inputs["Scale"].default_value = 25.0
    tree.links.new(info.outputs["Random"], far.inputs[0])
    for node in tree.nodes:
        if node.bl_idname == "ShaderNodeMapping":
            tree.links.new(far.outputs["Vector"], node.inputs["Location"])


def _held(stage):
    """Where the stalk is in Pao's paws in this frame. Its axis runs from his left paw (ours)
    through his right paw, which holds it higher, towards its top; when his mouth comes to
    that line, he is biting it, and the line is drawn through his mouth instead. Its top
    reaches OVER past the higher of them, unless that would put its foot in the ground: then
    it slides up in his paws. Gives the place of its foot (a 4 x 4 matrix, up the stalk is
    its z) and where along it, from the foot, his paws and his mouth are."""
    a = _np(stage.socket("palm_l"))[:3, 3]
    b = _np(stage.socket("palm_r"))[:3, 3]
    head = _np(stage.socket("head"))
    bite = _np(stage.socket("lips"))[:3, 3] - head[:3, 1] * BITE[0] - head[:3, 2] * BITE[1]
    up = _unit(b - a)
    off = bite - a
    near = float(np.linalg.norm(off - (off @ up) * up))
    biting = 1.0 - fx.smooth(near, 0.04, 0.06)
    guide = b + (bite - b) * biting
    up = _unit(guide - a)
    foot = guide + up * (OVER - STALK)
    floor = float(_np(stage.socket("ground"))[2, 3])
    under = floor + 0.1 - foot[2]
    if under > 0.0 and up[2] > 0.1:
        foot = foot + up * (under / up[2])
    across = _unit(np.cross(_np(stage.pao.matrix_world)[:3, 1], up))
    place = np.eye(4)
    place[:3, 0], place[:3, 1], place[:3, 2], place[:3, 3] = across, np.cross(up, across), up, foot
    return dict(at=place, floor=floor, paws=(float((a - foot) @ up), float((b - foot) @ up)),
                mouth=float((bite - foot) @ up) if biting > 0.5 else None)


def grip(stage, stalk, t=0.0):
    """Puts the stalk in Pao's paws, as he is in this frame: call it every frame, after he is
    on the stage. It lies across his body in ARMS["stalk_hold"], and goes up to his mouth as
    his arms go to ARMS["stalk_bite"] (which also turns his head to meet it); between the two
    it follows his paws. `t` only lets a little chalk sift from where his paws hold it: it
    is dead and dry. Gives where it is held (see crumble). With no Pao on the stage it is not
    there."""
    if stage.pao is None:
        for key in ("stalk", "stalk_dust", "stalk_haze", "stalk_chips", "stalk_sift"):
            stage.hide(stalk[key], True)
        return None
    hold = _held(stage)
    stalk["stalk"].matrix_world = _matrix(hold["at"])
    for piece, rest in zip(stalk["pieces"], stalk["rest"]):
        piece.matrix_basis = _matrix(rest)
    stage.hide(stalk["stalk"], False)
    for key in ("stalk_dust", "stalk_haze", "stalk_chips"):
        stage.hide(stalk[key], True)
    _sift(stage, hold, t)
    stage.hide(stalk["stalk_sift"], False)
    return hold


def _sift(stage, hold, t):
    """A dozen crumbs from under each paw, falling over and over, two seconds each."""
    rng = np.random.default_rng(5)
    foot, up = hold["at"][:3, 3], hold["at"][:3, 2]
    places, sizes = [], []
    for s in hold["paws"]:
        n = 12
        start = foot + up * s + rng.uniform(-1.0, 1.0, (n, 3)) * (0.05, 0.05, 0.02) - (0.0, 0.0, 0.08)
        drift = rng.normal(0.0, 0.02, (n, 3))
        size = rng.uniform(0.002, 0.005, n)
        age = ((t / 2.0 + rng.uniform(0.0, 1.0, n)) % 1.0) * 2.0
        at = start + drift * age[:, None]
        at[:, 2] = np.maximum(at[:, 2] - 0.2 * age, hold["floor"] + 0.3 * size)
        places.append(at)
        sizes.append(size * np.clip((2.0 - age) / 0.6, 0.0, 1.0))
    _motes(stage, "stalk_sift", np.concatenate(places), np.concatenate(sizes))


# What a puff is made of: soft powder that the air holds up, and crumbs that come down sooner.
# For each, how big its motes are (metres across) and how thick the air is for them (fx.fly).
POWDER = ((0.008, 0.026), 4.5)
CRUMBS = ((0.002, 0.005), 2.5)
HAZE = ((0.04, 0.11), 9.0)          # and the finest of it, a haze that hangs about him and thins away


def _haze(n, seed, at, speed, spread, born, within=0.25):
    """A haze of the finest chalk: big faint puffs that spread from a place, hang, sink a
    little, and thin away (see _settle). Gives it as a list of puffs, for _settle."""
    size, air = HAZE
    puff = fx.burst(n, seed, at, speed=speed, up=0.1, spread=spread, size=size, life=(1e6, 1e6), within=within)
    puff["born"] = puff["born"] + born
    puff["throw"][:, 2] = np.minimum(puff["throw"][:, 2], 0.3)
    return [(puff, air)]


def _puff(n, seed, at, speed, up, spread, born, within=0.1, fine=0.75):
    """A puff of chalk (see fx.burst), thrown at `born` seconds, that lasts: `fine` of it
    powder, soft round motes that the air holds up, and the rest crumbs. `at` is one place, or
    (n, 3) places, one for each mote. Gives the powder and the crumbs, each as a list of puffs
    with how thick the air is for them, for _settle."""
    at = np.asarray(at, float)
    out = []
    for k, (part, (size, air)) in enumerate(((fine, POWDER), (1.0 - fine, CRUMBS))):
        m = max(1, int(round(n * part)))
        where = at if at.ndim == 1 else (at[:m] if k == 0 else at[-m:])
        puff = fx.burst(m, seed + 1000 * k, where, speed=speed, up=up, spread=spread, size=size, life=(1e6, 1e6), within=within)
        puff["born"] = puff["born"] + born
        puff["throw"][:, 2] = np.minimum(puff["throw"][:, 2], 0.5)     # it puffs out and sinks: it is not blown up
        small = np.random.default_rng(seed + 1000 * k + 500).uniform(0.0, 1.0, m)
        puff["size"] = size[0] + (size[1] - size[0]) * small * small
        out.append([(puff, air)])
    return out


def crumble(stage, stalk, t, held=None):
    """The stalk crumbles to chalk: `t` seconds after it gave way. Before 0 nothing happens
    (it is as grip has it). At 0 the piece in his mouth is gone and chalk-white dust bursts
    from his mouth and his paws; the other pieces come away in turn, from his paws outwards,
    and fall slowly (the Moon's pull), turning over, and each shatters to dust and chips as it
    meets the ground. The dust hangs, and sinks; by 2.5 s it is all on the ground, and it
    stays there.

    Where it gave way is where his paws have it in this frame (as grip would put it), so keep
    his paws where they were while it falls (ARMS["stalk_bite"] held, or opening a little); or
    pass `held`, what grip gave in the frame it broke. Any t, in any order."""
    if t < 0.0 or (held is None and stage.pao is None):
        return grip(stage, stalk)
    hold = held or _held(stage)
    place, floor = hold["at"], hold["floor"]
    foot, up = place[:3, 3], place[:3, 2]
    crush = [s for s in (hold["mouth"],) + tuple(hold["paws"]) if s is not None]
    stalk["stalk"].matrix_world = _matrix(place)
    stage.hide(stalk["stalk"], False)
    stage.hide(stalk["stalk_sift"], True)
    # The dust from his mouth and his paws: a soft puff that spreads, hangs and sinks.
    dust, chips, haze = [], [], []
    if hold["mouth"] is not None:
        _add(dust, chips, _puff(700, 20, foot + up * hold["mouth"], speed=0.75, up=0.2, spread=0.05, born=0.0, within=0.2))
        haze += _haze(110, 50, foot + up * hold["mouth"], speed=1.0, spread=0.05, born=0.0)
    for k, s in enumerate(hold["paws"]):
        _add(dust, chips, _puff(300, 30 + k, foot + up * s, speed=0.55, up=0.1, spread=0.07, born=0.0, within=0.3))
        haze += _haze(55, 60 + k, foot + up * s, speed=0.7, spread=0.07, born=0.0)
    rng = np.random.default_rng(11)
    lift = np.linalg.inv(place)
    for i, (piece, rest) in enumerate(zip(stalk["pieces"], stalk["rest"])):
        late, spin, sideways, axis = rng.uniform(0.0, 0.04), rng.uniform(70.0, 220.0) * rng.choice((-1.0, 1.0)), rng.normal(0.0, 1.0, 3), rng.normal(0.0, 1.0, 3)
        s, half = rest[2, 3], 0.5 * PIECE * float(np.linalg.norm(rest[:3, 2]))
        if hold["mouth"] is not None and abs(s - hold["mouth"]) < half:
            stage.hide(piece, True)                               # bitten: it is in the dust from his mouth
            continue
        # It comes away when the crumbling reaches it, from the nearest place it was held,
        # and falls away from there, turning end over end.
        nearest = min(crush, key=lambda c: abs(s - c))
        away = 1.0 if s > nearest else -1.0
        start = 0.03 + 0.42 * max(0.0, abs(s - nearest) - half) + late
        whole = place @ rest
        middle, shape = whole[:3, 3], whole[:3, :3]
        throw = up * away * 0.1 + sideways * (0.05, 0.05, 0.0) - (0.0, 0.0, 0.02)
        axis = _unit(np.cross(up, axis))
        high = middle[2] - floor - DOWN
        meet = (throw[2] + math.sqrt(throw[2] ** 2 + 2.0 * fx.MOON * high)) / fx.MOON if high > 0.0 else 0.0
        age = t - start
        if age < 0.0:
            piece.matrix_basis = _matrix(rest)
        elif age < meet:
            fell = np.eye(4)
            fell[:3, :3] = _about(axis, spin * age) @ shape
            fell[:3, 3] = middle + throw * age - (0.0, 0.0, 0.5 * fx.MOON * age * age)
            piece.matrix_basis = _matrix(lift @ fell)
        stage.hide(piece, bool(age >= meet))
        # Where it parts from the rest, a little dust; where it meets the ground, it shatters:
        # dust from all of it, and chips of its shell that skitter and lie.
        _add(dust, chips, _puff(20, 100 + i, middle - up * away * half, speed=0.2, up=0.1, spread=0.05, born=start, within=0.05, fine=0.5))
        lying = _about(axis, spin * meet) @ up
        landed = middle + throw * meet - (0.0, 0.0, 0.5 * fx.MOON * meet * meet)
        scatter = np.random.default_rng(200 + i)
        inside = landed + scatter.uniform(-half, half, (104, 1)) * lying + scatter.normal(0.0, 0.035, (104, 3))
        inside[:, 2] = np.maximum(inside[:, 2], floor + 0.01)
        _add(dust, chips, _puff(90, 300 + i, inside[:90], speed=0.4, up=0.3, spread=0.01, born=start + meet, within=0.04))
        haze += _haze(12, 500 + i, landed + (0.0, 0.0, 0.03), speed=0.5, spread=(half, half, 0.02), born=start + meet, within=0.08)
        chip = fx.burst(14, 400 + i, inside[90:], speed=0.45, up=0.45, spread=0.01, size=(0.006, 0.014), life=(1e6, 1e6), within=0.04)
        chip["born"] = chip["born"] + start + meet
        chips.append((chip, 2.0))
    _settle(stage, "stalk_dust", dust, t, floor, round_=True)
    _settle(stage, "stalk_haze", haze, t, floor, round_=True, thin=True)
    _settle(stage, "stalk_chips", chips, t, floor)
    return hold


def _add(dust, chips, puffs):
    dust += puffs[0]
    chips += puffs[1]


def _settle(stage, name, puffs, t, floor, round_=False, thin=False):
    """Flies the motes of some puffs (each with how thick the air is for it) to where they
    are at `t`, on the ground if they have come down to it, and lying flat there. What is
    still in the air as SETTLED comes near is brought down with the rest, so that by then
    all of it is on the ground. `round_` makes them soft round puffs (see _motes); with
    `thin` they thin away to nothing instead, from 0.7 s after each is thrown, and all of
    them by SETTLED: the finest dust, that the air carries off."""
    places, sizes, turns, flats = [np.zeros((0, 3))], [np.zeros(0)], [np.zeros(0)], [np.zeros(0)]
    late = fx.smooth(t, SETTLED - 0.6, 0.6)
    for puff, air in puffs:
        at, there = fx.fly(puff, t, pull=fx.MOON, air=air)
        age = np.clip(t - puff["born"], 0.0, None)
        low = floor + (0.12 if round_ else 0.3) * puff["size"]
        up = np.maximum(at[:, 2] - low, 0.0) * (1.0 - late)
        at[:, 2] = low + up
        size = puff["size"]
        if thin:
            left = 1.0 - np.clip((age - 0.7) / 1.1, 0.0, 1.0)
            size = size * np.sqrt(left) * (1.0 - fx.smooth(t, SETTLED - 0.5, 0.5))
            there = there & (size > 1e-4)
        places.append(at[there])
        sizes.append(size[there])
        turns.append((puff["turn"] + puff["spin"] * (1.0 - np.exp(-air * age)) / air)[there])
        flats.append((0.3 + 0.7 * np.clip(up / 0.03, 0.0, 1.0))[there])
    places, sizes, turns, flats = (np.concatenate(v) for v in (places, sizes, turns, flats))
    none = len(places) == 0
    if none:
        places, sizes, turns, flats = np.zeros((1, 3)), np.full(1, 0.001), np.zeros(1), np.ones(1)
    thing = _motes(stage, name, places, sizes, turn=turns, squash=flats, round_=round_)
    stage.hide(thing, bool(none))
    return thing


# ---------------------------------------------------------------- how he holds his arms for each

# Merged into a pose (`pose.update(ARMS["chest"])`). Each is (raised, forward, across, bent,
# rolled) in degrees, as panda.mf.arm takes them, found with the model's own reach() so that
# his paws are where the prop is held; none bends an elbow past 30. A few also open his
# mouth or turn his head, where the prop needs it.
ARMS = {
    # carry(how="chest"): the capsule hugged to his chest, a paw either side of it, its
    # middle 0.34 m in front of him and 0.5 m up. A small bow of his head (head_nod=8) has him
    # look down at it.
    "chest": dict(arm_l=(-26.9, 66.5, 25.2, 13.4, 0.0), arm_r=(-26.9, 66.5, 25.2, 13.4, 0.0)),
    # carry(how="up"): held up before his face in both paws, its cap at his lips: food goes up
    # to the mouth (S05, S06: he lifts it to his open mouth, and his breath clears its frost).
    # Its middle is 0.36 m in front of him and 0.6 m up (head_nod=4). Seen straight on, the cap
    # hides his mouth: a three-quarter view sees his face over it.
    "up": dict(arm_l=(28.7, 66.4, 77.6, 13.3, 0.0), arm_r=(28.7, 66.4, 77.6, 13.3, 0.0)),
    # carry(how="paw_r") and "paw_l": in one paw, held out a little; the other arm hangs.
    "paw_r": dict(arm_r=(0.0, 52.0, 34.0, 26.0, 0.0), arm_l=(4.0, 0.0, 0.0, 6.0, 0.0)),
    "paw_l": dict(arm_l=(0.0, 52.0, 34.0, 26.0, 0.0), arm_r=(4.0, 0.0, 0.0, 6.0, 0.0)),
    # carry(how="mouth"): by its ring in his mouth, his paws free for climbing.
    "mouth": dict(arm_l=(10.0, 20.0, 0.0, 10.0, 0.0), arm_r=(10.0, 20.0, 0.0, 10.0, 0.0), mouth=0.25),
    # grip(): the stalk across his body, low on our left and up past his shoulder on our right.
    "stalk_hold": dict(arm_l=(-5.4, 45.6, 36.8, 4.8, 0.0), arm_r=(28.5, 58.4, 75.0, 0.0, 0.0)),
    # grip(), and then crumble(): raised to his mouth, his head turned to it (to our right) and
    # bowed, and his mouth open on top of it.
    "stalk_bite": dict(arm_l=(-3.8, 29.1, 46.5, 24.5, 0.0), arm_r=(-4.8, 63.2, 50.1, 0.0, 0.0), head_yaw=30.0, head_nod=20.0, mouth=0.35),
}
