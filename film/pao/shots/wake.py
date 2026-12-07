"""The counter on his pod rolls over to 5,000, the pod dies, the frost melts, and Pao wakes.

The film's first picture, and its hook: looking straight down through the frosted lid of the
pod on to his sleeping face, with the readout at the lower right counting the years he has
slept, and the pod's cyan along the bottom. It also plants the picture that S06 (seed) repeats
with the seed under its frosted glass, so its framing is kept plain: his face in the left two
thirds, the readout lower right, the strip along the bottom edge.

The readout is the pod's own screen, brought in close for this shot (it stands beside the pod,
out of the picture, and would be too small to read here); it says what `vault.years` has it say.
"""
import math

import numpy as np

from kit import fx
from kit.panda import mf

from ..sets import vault

FRAMES = 75
SET = "vault"
CUES = {"tick1": 0.000, "tick2": 0.625, "tick3": 1.250, "rolls": 1.875, "dies": 2.125, "eyes": 2.375, "gasp": 2.875}
STILLS = (0.0, 1.25, 1.875, 2.25, 2.42, 2.54, 2.83, 3.0)

# The count, and when each number comes up.
COUNTS = (("4,997", "tick1"), ("4,998", "tick2"), ("4,999", "tick3"), ("5,000", "rolls"))
MELTS = 0.5                                 # seconds the frost takes to melt back from the middle: 12 frames
CLEAR = 0.7                                 # and how much of it is left round the edges when it has
GLINT = 0.2                                 # how brightly its edge glints as it melts
FACE = (0.0, -0.82, 0.58)                   # the frost over his face, in the lid's own measurements (as vault's _rime)
DIM = 0.3                                   # how brightly the readout glows once the pod is dead, of what it did

# The camera: straight down on to his face, his crown at the top of the picture. Locked off.
CAMERA = dict(at=(0.2, -2.94, 2.75), look=(0.2, -2.81, 0.9), lens=50)

# Where the pod's screen is brought to for this shot: the middle of its face, and how big it is
# made (it is 0.66 m across as built). It is turned to face the camera, square on.
SCREEN_AT = (0.457, -2.932, 1.33)
SCREEN_SIZE = 0.65

# The light. Before the pod dies its frost is lit from within, and so glows most in the middle;
# the room's own light from above is turned down for it (it lit the lid evenly, milky), and the
# light the pod throws on the floor is not seen. Once it is dead, the readout lights his face.
TOP = 220.0                                 # watts, of the set's 400
RIME = 0.12                                 # how brightly the frost glows, of the set's 0.45
LEFT = 0.25                                 # and how much of that it keeps once the pod is dead (the readout's light in it)
STRIP = 3.0                                 # and the strip along the bottom, of the set's 6: cyan, not white
READOUT = 1.6                               # watts of the readout's light on his face, at its brightest
MOTES = 14                                  # a few motes of dust over the lid
FOG, FOG_GLOW = 0.62, 0.4                   # how thick his breath's mist on the glass gets, and how much light it gives back


def _at(name):
    return CUES[name]


# His one blink: the frame it starts on, and how far his lids are down on each of its frames. It
# is over a frame before the gasp (f69), so that he gasps with his eyes open.
BLINK = (64, (0.6, 1.0, 1.0, 0.45))


def _blink(t):
    k = int(round(t * 24.0)) - BLINK[0]
    return BLINK[1][k] if 0 <= k < len(BLINK[1]) else 0.0


def act(t):
    """Asleep, breathing slowly; the eyes snap open, pupils tiny; they widen, he blinks, his
    ears come up; a small gasp."""
    pose = vault._lying(head_tilt=-14.0, head_yaw=6.0)
    breath = 0.5 + 0.5 * math.sin(2 * math.pi * t / 3.4 - 1.2)          # slow, and barely seen
    pose.update(breath=0.9 * breath, mouth=0.035 + 0.02 * breath, ears=((6.0, 4.0), (6.0, 4.0)))
    opens = _at("eyes")
    # Just before: something has changed, and his nose twitches up. (His lids stay shut: squeezed
    # from below, from up here they looked half open, and the snap was lost.)
    squeeze = mf.bump(t, opens - 0.2, 0.22)
    # The eyes snap open between one frame and the next, on the cue, and stay wide; but for one
    # quick blink, done before the gasp.
    shut = 1.0 - fx.smooth(t, opens - 0.03, 0.03)
    pose["eyes"] = mf.lids(max(shut, _blink(t)), 0.0)
    # Pupils tiny with the fright, then opening wide as he takes it in.
    small = fx.smooth(t, opens - 0.03, 0.03)
    wide = fx.smooth(t, opens + 0.17, 0.2)
    pose["pupil"] = 1.0 - 0.45 * small + 0.55 * wide
    # His ears come up: forwards, with a little overshoot.
    ears = fx.smooth(t, opens + 0.25, 0.2) + 0.25 * mf.settle(t, opens + 0.45, 3.0, 6.0)
    pose["ears"] = tuple((6.0 - 16.0 * ears, 4.0 - 12.0 * ears) for _ in range(2))
    pose["head_nod"] = 2.5 * squeeze - 3.0 * fx.smooth(t, opens, 0.15)
    # The gasp: a small sharp breath in, his mouth open, his chin up a little.
    gasp = _at("gasp")
    takes = fx.smooth(t, gasp - 0.04, 0.1)
    pose["mouth"] = max(pose["mouth"], 0.3 * takes)
    pose["breath"] += 1.4 * takes
    pose["head_nod"] -= 3.0 * takes
    return pose


def camera(t):
    return dict(CAMERA)


# ---------------------------------------------------------------- what the shot adds

def _matrix(at=(0.0, 0.0, 0.0), turn=None, size=1.0):
    out = np.eye(4)
    if turn is not None:
        out[:3, :3] = turn
    out[:3, :3] *= size
    out[:3, 3] = at
    return out


def _facing(normal, up):
    """A turn that takes a thing's front (-y, as the screen was built) to `normal`, with its own up
    (+z) as near `up` as it can be."""
    n = np.asarray(normal, float)
    n /= np.linalg.norm(n)
    u = np.asarray(up, float) - n * (np.asarray(up, float) @ n)
    u /= np.linalg.norm(u)
    x = np.cross(-n, u)                     # its own +x: across, to the right as we face it
    return np.stack([x, -n, u], axis=1)


def _bring_screen(stage):
    """Brings the pod's screen, its hood, its lights and its words in from beside the pod to the
    lower right of the picture, square on to the camera."""
    from mathutils import Matrix
    pod = stage.kept["set"]["pod"]
    parts = [pod[name] for name in ("pod_readout", "pod_readout_hood", "pod_leds", "pod_readout_chin")]
    parts += [stage.thing("ReadoutBig"), stage.thing("ReadoutSmall")]
    stage.hide(pod["pod_readout_arm"])
    # As built: its middle, and its turn (tipped back, then turned to our right).
    built = vault._local((vault.SCREEN[0], vault.SCREEN[1], vault.SCREEN[2]))
    a, b = math.radians(vault.TILT), math.radians(vault.TURN)
    tip = np.array([[1, 0, 0], [0, math.cos(a), -math.sin(a)], [0, math.sin(a), math.cos(a)]])
    turn = np.array([[math.cos(b), -math.sin(b), 0], [math.sin(b), math.cos(b), 0], [0, 0, 1]])
    was = _matrix(built, turn @ tip)
    eye = np.asarray(CAMERA["at"], float)
    look = np.asarray(CAMERA["look"], float)
    up = np.cross(np.cross(look - eye, (0.0, 0.0, 1.0)), look - eye)       # the picture's own up
    now = _matrix(SCREEN_AT, _facing(eye - np.asarray(SCREEN_AT), up), SCREEN_SIZE)
    move = Matrix((now @ np.linalg.inv(was)).tolist())
    import bpy
    bpy.context.view_layer.update()
    for part in parts:
        part.matrix_world = move @ part.matrix_world


def _veil(stage):
    """Thins the frost over his face, so that his eye patches and ears are seen through it from
    the first frame, while round them it is thick: the pod's frost is as thick over his face as
    anywhere else, and from above it hid him."""
    m = stage.kept["set"]["rime"]
    tree = m.node_tree
    out = next(n for n in tree.nodes if n.type == "OUTPUT_MATERIAL")
    mix = out.inputs["Surface"].links[0].from_node
    thick = mix.inputs["Factor"].links[0].from_socket
    where = tree.nodes.new("ShaderNodeTexCoord")
    far = tree.nodes.new("ShaderNodeVectorMath")
    far.operation = "DISTANCE"
    far.inputs[1].default_value = FACE
    tree.links.new(where.outputs["Object"], far.inputs[0])
    thin = tree.nodes.new("ShaderNodeMapRange")
    thin.name = "Veil"
    thin.inputs["From Min"].default_value, thin.inputs["From Max"].default_value = 0.2, 0.42
    thin.inputs["To Min"].default_value, thin.inputs["To Max"].default_value = 0.28, 1.0
    tree.links.new(far.outputs["Value"], thin.inputs["Value"])
    less = tree.nodes.new("ShaderNodeMath")
    less.operation = "MULTIPLY"
    tree.links.new(thick, less.inputs[0])
    tree.links.new(thin.outputs["Result"], less.inputs[1])
    tree.links.new(less.outputs["Value"], mix.inputs["Factor"])


def _casts_nothing(stage):
    """The frost casts no shadow. It is a film of ice on glass, and lets the room's light through;
    but to the renderer a shadow ray is stopped by it, and once the pod was dead, what was left of
    the frost round the edges laid dark blots on him and on the bed below."""
    tree = stage.kept["set"]["rime"].node_tree
    out = next(n for n in tree.nodes if n.type == "OUTPUT_MATERIAL")
    was = out.inputs["Surface"].links[0].from_socket
    which = tree.nodes.new("ShaderNodeLightPath")
    clear = tree.nodes.new("ShaderNodeBsdfTransparent")
    mix = tree.nodes.new("ShaderNodeMixShader")
    tree.links.new(which.outputs["Is Shadow Ray"], mix.inputs["Factor"])
    tree.links.new(was, mix.inputs[1])
    tree.links.new(clear.outputs["BSDF"], mix.inputs[2])
    tree.links.new(mix.outputs["Shader"], out.inputs["Surface"])


def _thaw_edge(stage):
    """The edge of the frost glints as it melts: a ragged line of wet light where the ice is going,
    that runs out from over his face (the frost goes from there first: see vault's `frost`). The
    frost over his face is thin, so that he is seen through it, and without this its going read
    only as a haze lifting. "Melting" sets how brightly it glints. It is seen and lights nothing."""
    tree = stage.kept["set"]["rime"].node_tree
    new, link = tree.nodes.new, tree.links.new
    out = next(n for n in tree.nodes if n.type == "OUTPUT_MATERIAL")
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
    cover = tree.nodes["Grown"].outputs["Result"]          # 0 melted, 1 frost, and between on the edge
    edge = maths("MULTIPLY", maths("MULTIPLY", cover, maths("SUBTRACT", 1.0, cover)), 4.0)
    edge = maths("POWER", edge, 2.0)                         # a thin line, not a band
    # Not over his face: it goes from there just as his eyes snap open, and white blots hid them.
    far = new("ShaderNodeVectorMath")
    far.operation = "DISTANCE"
    far.inputs[1].default_value = FACE
    link(new("ShaderNodeTexCoord").outputs["Object"], far.inputs[0])
    clear_of = new("ShaderNodeMapRange")
    clear_of.inputs["From Min"].default_value, clear_of.inputs["From Max"].default_value = 0.17, 0.27
    link(far.outputs["Value"], clear_of.inputs["Value"])
    edge = maths("MULTIPLY", edge, clear_of.outputs["Result"])
    melting = new("ShaderNodeValue")
    melting.name = "Melting"
    seen = new("ShaderNodeLightPath").outputs["Is Camera Ray"]
    glint = new("ShaderNodeEmission")
    glint.inputs["Color"].default_value = (0.8, 0.95, 1.0, 1.0)
    link(maths("MULTIPLY", maths("MULTIPLY", edge, melting.outputs[0]), seen), glint.inputs["Strength"])
    both = new("ShaderNodeAddShader")
    link(was, both.inputs[0])
    link(glint.outputs["Emission"], both.inputs[1])
    link(both.outputs["Shader"], out.inputs["Surface"])


def _hoop(stage):
    """A cyan strip along the lid's near hoop, which crosses the bottom of the picture: it glows
    and dies with the pod's other strips (it is made of the same stuff)."""
    a = np.linspace(math.radians(8), math.radians(172), 60)
    rx, rz, r = 0.754 + 0.006, 0.624 + 0.006, 0.011
    ring = np.linspace(0, 2 * math.pi, 8, endpoint=False)
    corners, tris = [], []
    for i, u in enumerate(a):
        middle = np.array([rx * math.cos(u), -3.1, vault.HINGE[2] + rz * math.sin(u)])
        out_ = np.array([math.cos(u) / rx, 0.0, math.sin(u) / rz])
        out_ /= np.linalg.norm(out_)
        for v in ring:
            corners.append(middle + r * (math.cos(v) * out_ + math.sin(v) * np.array([0.0, 1.0, 0.0])))
    n = len(ring)
    for i in range(len(a) - 1):
        for j in range(n):
            p, q = i * n + j, i * n + (j + 1) % n
            tris += [(p, p + n, q), (q, p + n, q + n)]
    stage.shape("WakeHoop", np.array(corners), np.array(tris), material=stage.kept["set"]["strip"])


def _fog(stage):
    """Where his gasp fogs the glass: a round soft patch on the inside of the lid over his mouth,
    pale where it is thick, with a ragged edge, and made of fine drops. "Amount" sets how much of
    it there is. It is paler than his fur, as mist on a window is: dim and solid, it was a grey
    smudge over his mouth."""
    import bpy
    m = bpy.data.materials.new("WakeFog")
    tree = m.node_tree
    tree.nodes.clear()
    new, link = tree.nodes.new, tree.links.new
    where = new("ShaderNodeTexCoord")
    far = new("ShaderNodeVectorMath")
    far.operation = "LENGTH"
    link(where.outputs["Object"], far.inputs[0])
    grain = new("ShaderNodeTexNoise")
    grain.inputs["Scale"].default_value, grain.inputs["Detail"].default_value = 18.0, 4.0
    link(where.outputs["Object"], grain.inputs["Vector"])
    ragged = new("ShaderNodeMath")
    ragged.operation = "MULTIPLY_ADD"
    ragged.inputs[1].default_value = 0.05
    link(grain.outputs["Fac"], ragged.inputs[0])
    link(far.outputs["Value"], ragged.inputs[2])
    reach = new("ShaderNodeValue")
    reach.name = "Reach"
    edge = new("ShaderNodeMapRange")
    link(ragged.outputs["Value"], edge.inputs["Value"])
    edge.inputs["From Min"].default_value = 0.0
    link(reach.outputs[0], edge.inputs["From Max"])
    edge.inputs["To Min"].default_value, edge.inputs["To Max"].default_value = 1.0, 0.0
    amount = new("ShaderNodeValue")
    amount.name = "Amount"
    thick = new("ShaderNodeMath")
    thick.operation = "MULTIPLY"
    link(edge.outputs["Result"], thick.inputs[0])
    link(amount.outputs[0], thick.inputs[1])
    # The drops: a fine grain, so that it reads as mist and not as a smear.
    drops = new("ShaderNodeTexNoise")
    drops.inputs["Scale"].default_value, drops.inputs["Detail"].default_value = 260.0, 1.0
    link(where.outputs["Object"], drops.inputs["Vector"])
    grain = new("ShaderNodeMapRange")
    grain.inputs["From Min"].default_value, grain.inputs["From Max"].default_value = 0.35, 0.65
    grain.inputs["To Min"].default_value, grain.inputs["To Max"].default_value = 0.55, 1.0
    link(drops.outputs["Fac"], grain.inputs["Value"])
    dotted = new("ShaderNodeMath")
    dotted.operation = "MULTIPLY"
    link(thick.outputs[0], dotted.inputs[0])
    link(grain.outputs["Result"], dotted.inputs[1])
    thick = dotted
    pale = new("ShaderNodeBsdfDiffuse")
    pale.inputs["Color"].default_value = (0.85, 0.93, 0.97, 1.0)
    glow = new("ShaderNodeEmission")
    glow.inputs["Color"].default_value = (0.72, 0.9, 1.0, 1.0)
    glow.inputs["Strength"].default_value = FOG_GLOW
    both = new("ShaderNodeAddShader")
    link(pale.outputs[0], both.inputs[0])
    link(glow.outputs[0], both.inputs[1])
    mix = new("ShaderNodeMixShader")
    link(thick.outputs[0], mix.inputs["Factor"])
    link(new("ShaderNodeBsdfTransparent").outputs[0], mix.inputs[1])
    link(both.outputs[0], mix.inputs[2])
    link(mix.outputs[0], new("ShaderNodeOutputMaterial").inputs["Surface"])
    n = 40
    ring = np.linspace(0, 2 * math.pi, n, endpoint=False)
    corners = np.concatenate([[[0.0, 0.0, 0.0]], np.c_[0.14 * np.cos(ring), 0.14 * np.sin(ring), np.zeros(n)]])
    tris = [[0, 1 + i, 1 + (i + 1) % n] for i in range(n)]
    sheet = stage.shape("WakeFog", corners, np.array(tris), material=m)
    sheet.visible_shadow = sheet.visible_diffuse = False
    stage.place(sheet, at=(0.0, -2.86, 1.285))
    return sheet


def _readout_light(stage):
    """The light of the readout on his face: dim and cold, from the lower right. It is what is
    left once the pod dies."""
    light = stage.panel(at=(0.62, -3.05, 1.35), look=(0.0, -2.75, 1.05), strength=0.0, colour="#9fe9ff", size=0.35, name="WakeReadout")
    return vault._unseen(light, glints=True)


def dress(stage):
    kept = stage.kept["set"]
    # What the camera cannot see costs time all the same: the dead pods, the door and what is
    # beyond it, the vapour, and the room itself (only a corner of its floor was seen, past the
    # lid, and it is as dark without it).
    for one in kept["dead"]:
        stage.hide(one[""])
    for part in kept["door"].values():
        stage.hide(part)
    for thing in (kept["outside"], kept["blade"], kept["pour"], *kept["tub"], *kept["fog"], *kept["room"].values()):
        stage.hide(thing)
    vault.years_shown(stage)
    _bring_screen(stage)
    _veil(stage)
    _casts_nothing(stage)
    _thaw_edge(stage)
    # A look through the lid at his face crosses glass, frost and the mist of his breath, and the
    # light on his face then crosses the frost and glass again: past eight such crossings the
    # renderer gives up and calls it shadow, and his breath's mist laid a dark disc on his face.
    stage.scene.cycles.transparent_max_bounces = 16
    _hoop(stage)
    stage.kept["fog"] = _fog(stage)
    stage.kept["light"] = _readout_light(stage)
    stage.lit(stage.thing("Top"), TOP)


def _flash(t):
    """How brightly the readout's digits glow: a little brighter as each number comes up, and on
    5,000 they flash twice; once the pod is dead they are dim."""
    f = t * 24.0
    rolls = _at("rolls") * 24.0
    if f >= rolls:
        k = f - rolls
        if k < 2:
            return 1.7
        if k < 3:
            return 0.08
        if k < 5:
            return 1.7
        if k < 6:
            return 0.08
        return 1.0 if t < _at("dies") else DIM
    since = min(f - _at(name) * 24.0 for _, name in COUNTS[:3] if f >= _at(name) * 24.0)
    return 1.0 + 0.5 * math.exp(-since / 2.0)


def _power(t):
    """The pod's strength: whole until it dies, then out in four frames, with a stutter."""
    k = (t - _at("dies")) * 24.0
    if k < 0:
        return 1.0
    return (0.35, 0.7, 0.15, 0.04)[int(k)] if k < 4 else 0.0


def tick(stage, t):
    kept = stage.kept["set"]
    vault.power(stage, _power(t))
    # The frost keeps a little light once the pod is dead, so that what is left of it round the
    # edges stays white: unlit, it was dark blots.
    stage.glows(kept["rime"], RIME * max(_power(t), LEFT))
    stage.glows(kept["strip"], STRIP * _power(t))
    stage.lit(kept["pod_lights"][3][0], 0.0)
    vault.lamp(stage, 0.0)
    vault.door(stage, 0.0)
    vault.lid(stage, 0.0)
    vault.vapour(stage, -1.0)
    vault.dust(stage, t)
    places, sizes = fx.hang(MOTES, 5, (-0.25, -3.1, 1.45), (0.65, -2.6, 2.1), t, speed=0.02, size=(0.003, 0.006))
    stage.motes("WakeMotes", places, sizes, material=kept["dust"])
    count = [number for number, name in COUNTS if t >= _at(name) - 1e-6][-1]
    vault.years(stage, count)
    # The readout outlives the pod, dimly.
    glow = _flash(t)
    stage.glows(kept["text"], 5.0 * glow)
    stage.glows(kept["screen"], 0.15 * min(1.0, max(glow, DIM)) if t < _at("dies") else 0.15 * DIM)
    stage.lit(stage.kept["light"], READOUT * glow)
    # The frost melts back from the middle once the pod is dead, its edge glinting as it goes.
    vault.frost(stage, 1.0 - (1.0 - CLEAR) * fx.smooth(t, _at("dies"), MELTS))
    melting = fx.smooth(t, _at("dies"), 0.04) * (1.0 - fx.smooth(t, _at("dies") + MELTS - 0.08, 0.2))
    kept["rime"].node_tree.nodes["Melting"].outputs[0].default_value = GLINT * melting
    # His gasp fogs the glass over his mouth.
    fog = stage.kept["fog"].active_material.node_tree.nodes
    k = fx.smooth(t, _at("gasp"), 0.12)
    fog["Amount"].outputs[0].default_value = FOG * k
    fog["Reach"].outputs[0].default_value = 0.04 + 0.07 * k
    stage.hide(stage.kept["fog"], k <= 0.0)
