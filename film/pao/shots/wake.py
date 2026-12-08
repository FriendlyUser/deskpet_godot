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
CLEAR = 0.66                                # and how much of it is left round the edges when it has
GLINT = 0.08                                # how brightly its wet edge glints as it melts
FACE = (0.0, -0.82, 0.58)                   # the frost over his face, in the lid's own measurements (as vault's _rime)
DIM = 0.3                                   # how brightly the readout glows once the pod is dead, of what it did

# The frost, as this close look has it (see `_frost`): white crystals of ice on the inside of the
# glass, a crust of them round the edges of the picture, thinning over his face to a few fine ones
# with little between them, so that his eye patches and his ears are seen through it.
VEINS = ((8.0, 6.0, 0.06, 1.0, 0.0), (24.0, 4.0, 0.04, 0.85, 0.6), (70.0, 3.0, 0.03, 0.6, 1.0))   # each size of crystal: how many to a metre,
                                            # how finely branched, how thin, how strong, and how much of that over his face
FIRST = (1.4, 0.36)                         # how the melt runs out from his face: how much later it reaches a place for each metre
                                            # it is from his face, and how much sooner than the set's it is gone from over his face
THIN = (0.2, 0.36)                          # from over the middle of his face: where the frost is thinnest, and where it is a crust (metres)
SHEET = (0.0, 0.3)                          # how thick it is between the crystals, there and there
REACH = (0.35, 1.0)                         # and how thick the crystals are
RELIEF = 0.7                                # how far the crystals stand out, to catch the light that glances across them
GRAIN = (160.0, 0.3)                        # and the grains of the rime between them: how many to a metre, and how far they stand out
THROUGH = 0.15                              # how much light the frost lets through, of what falls on it from inside the pod
GLASS = (0.97, 0.985, 1.0)                  # what the lid's glass lets through, each time a look or a light crosses it: the set's
                                            # tint, crossed four times on the way to his face and back, made everything under the
                                            # lid teal, his white fur and all

# The camera: straight down on to his face, his crown at the top of the picture. Locked off.
CAMERA = dict(at=(0.2, -2.94, 2.75), look=(0.2, -2.81, 0.9), lens=50)

# Where the pod's screen is brought to for this shot: the middle of its face, and how big it is
# made (it is 0.66 m across as built). It is turned to face the camera, square on.
SCREEN_AT = (0.457, -2.932, 1.33)
SCREEN_SIZE = 0.65

# The light. Round the pod it is black: the room's own light from above is out (from straight
# over the lid it lit the frost and the floor flat, a milky haze). The frost is lit by a cold light
# low on the left, towards the head of the pod, that glances across the lid, so that its crystals
# catch it, and that lights nothing else; it is the room's, and outlives the pod. Before the pod dies its own cyan
# lights his face from inside, and a little of it glows in the crust round the edges; once it is
# dead the readout lights his face, dimly, and a faint cold light from over his head gives it its
# shape. Nothing is warm.
TOP = 0.0                                   # watts, of the set's 400
GLANCE = dict(at=(-1.7, -1.6, 2.1), look=(0.3, -2.9, 1.3), strength=250.0, size=0.6)     # the light across the frost
FACE_LIGHT = dict(at=(-0.35, -1.95, 2.3), look=(0.05, -2.85, 0.95), strength=3.0, size=0.8)   # and on him
POD = (1.2, 2.0, 0.8)                       # watts of the pod's own lights while it works: on his face from the lid, up from the
                                            # foot of the rim, and up from the strip inside the rim on to the frost (the set's 4
                                            # lit the frost from behind, evenly, a cyan haze)
RIME = 0.05                                 # how brightly the frost's crust glows with the pod's cyan, of the set's 0.45
LEFT = 0.0                                  # and how much of that it keeps once the pod is dead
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


def _frost(stage):
    """The frost on the inside of the lid, made anew for this close look (the set's own reads, from
    straight above, as an even haze): white crystals of ice that branch like ferns, a crust of them
    round the edges of the picture, thinning over his face to a few fine ones with little between
    them (VEINS, THIN, SHEET, REACH), so that his eye patches and ears are seen through it. The
    crystals stand out (RELIEF), and so do the grains of rime between them (GRAIN), and catch the
    light that glances across the lid. Where it is a crust, a little of the pod's cyan glows in it
    ("Glow", which `power` and the tick set). It grows and melts as the set's does ("Grown", which
    `vault.frost` moves): from over his face first, and quickly, so that his face is clear as his
    eyes open (FIRST), and then outwards, with a ragged edge; that edge glints, wet, as it goes
    ("Melting"), but not over his face, where white blots hid his eyes as they opened. It casts no shadow: it is a film of ice on
    glass, and lets the light through (to the renderer a shadow ray is stopped by it, and once the
    pod was dead what was left of it laid dark blots on him). Only the face of it that looks at us
    is frost: a look through it crosses two."""
    tree = stage.kept["set"]["rime"].node_tree
    tree.nodes.clear()
    new, link = tree.nodes.new, tree.links.new

    def maths(how, a, b=0.0, c=0.0):
        node = new("ShaderNodeMath")
        node.operation = how
        for socket, x in zip(node.inputs, (a, b, c)):
            if isinstance(x, (int, float)):
                socket.default_value = x
            else:
                link(x, socket)
        return node.outputs[0]

    def ramp(x, low, high, to_low=0.0, to_high=1.0, name=None):
        node = new("ShaderNodeMapRange")
        node.clamp = True
        if name:
            node.name = name
        node.inputs["From Min"].default_value, node.inputs["From Max"].default_value = low, high
        node.inputs["To Min"].default_value, node.inputs["To Max"].default_value = to_low, to_high
        link(x, node.inputs["Value"])
        return node.outputs["Result"]

    def noise(scale, detail, rough=0.5):
        node = new("ShaderNodeTexNoise")
        node.inputs["Scale"].default_value, node.inputs["Detail"].default_value, node.inputs["Roughness"].default_value = scale, detail, rough
        link(where, node.inputs["Vector"])
        return node.outputs["Fac"]

    def shader(kind, colour=None, **inputs):
        node = new(kind)
        if colour is not None:
            node.inputs["Color"].default_value = (*colour, 1.0)
        for name, v in inputs.items():
            node.inputs[name.replace("_", " ")].default_value = v
        return node

    def mixed(factor, a, b):
        node = new("ShaderNodeMixShader")
        if isinstance(factor, (int, float)):
            node.inputs["Factor"].default_value = factor
        else:
            link(factor, node.inputs["Factor"])
        link(a, node.inputs[1])
        link(b, node.inputs[2])
        return node.outputs["Shader"]

    where = new("ShaderNodeTexCoord").outputs["Object"]
    far = new("ShaderNodeVectorMath")
    far.operation = "DISTANCE"
    far.inputs[1].default_value = FACE
    link(where, far.inputs[0])
    far = far.outputs["Value"]
    # Where it has grown, as the set's frost has it, so that vault.frost melts it the same way.
    # (Over his face it goes first, and quickly, so that it is gone as his eyes open.)
    grown = maths("MULTIPLY_ADD", noise(6.0, 3.0, 0.65), 0.7, maths("MULTIPLY_ADD", far, FIRST[0], -FIRST[1]))
    grown = maths("MULTIPLY_ADD", noise(38.0, 2.0), 0.14, grown)
    cover = ramp(grown, 0.0, 1.0, name="Grown")
    # The crystals: thin veins where noises cross their middles, at three sizes, the finer the
    # fainter, and nothing between them.
    crystals = None
    for scale, detail, thin, strong, near in VEINS:
        off = maths("ABSOLUTE", maths("MULTIPLY_ADD", noise(scale, detail, 0.62), 2.0, -1.0))
        vein = maths("MULTIPLY", ramp(off, 0.0, thin, strong, 0.0), ramp(far, THIN[0], THIN[1], near, 1.0))
        crystals = vein if crystals is None else maths("MAXIMUM", crystals, vein)
    # How much of it there is: a sheet between the crystals, and the crystals, both thinning over his face.
    sheet = ramp(far, THIN[0], THIN[1], SHEET[0], SHEET[1])
    amount = maths("MAXIMUM", sheet, maths("MULTIPLY", crystals, ramp(far, THIN[0], THIN[1], REACH[0], REACH[1])))
    front = maths("SUBTRACT", 1.0, new("ShaderNodeNewGeometry").outputs["Backfacing"])
    amount = maths("MULTIPLY", maths("MULTIPLY", amount, cover), front)
    # White ice, the crystals standing out, and letting light through.
    relief = new("ShaderNodeBump")
    relief.inputs["Strength"].default_value = RELIEF
    link(maths("MULTIPLY_ADD", noise(GRAIN[0], 2.0), GRAIN[1], crystals), relief.inputs["Height"])
    white = shader("ShaderNodeBsdfPrincipled", Roughness=0.35)
    white.inputs["Base Color"].default_value = (0.86, 0.93, 1.0, 1.0)
    link(relief.outputs["Normal"], white.inputs["Normal"])
    through = shader("ShaderNodeBsdfTranslucent", (0.62, 0.86, 1.0))
    ice = mixed(THROUGH, white.outputs["BSDF"], through.outputs["BSDF"])
    # The pod's cyan in the crust: seen, but lighting nothing (it would light him from all round).
    glow = shader("ShaderNodeEmission", (0.5, 0.88, 1.0), Strength=0.0)
    glow.name = "Glow"
    crust = ramp(far, THIN[0], THIN[1])
    lit = new("ShaderNodeLightPath")
    dark = shader("ShaderNodeBsdfTransparent", (0.0, 0.0, 0.0))
    seen = mixed(maths("MAXIMUM", lit.outputs["Is Diffuse Ray"], maths("SUBTRACT", 1.0, crust)), glow.outputs["Emission"], dark.outputs["BSDF"])
    # Its wet edge as it melts: a ragged line where it is going, not over his face.
    edge = maths("POWER", maths("MULTIPLY", maths("MULTIPLY", cover, maths("SUBTRACT", 1.0, cover)), 4.0), 2.0)
    edge = maths("MULTIPLY", edge, ramp(far, 0.17, 0.27))
    melting = new("ShaderNodeValue")
    melting.name = "Melting"
    wet = shader("ShaderNodeEmission", (0.8, 0.95, 1.0))
    link(maths("MULTIPLY", maths("MULTIPLY", edge, melting.outputs[0]), lit.outputs["Is Camera Ray"]), wet.inputs["Strength"])
    both = new("ShaderNodeAddShader")
    link(ice, both.inputs[0])
    link(seen, both.inputs[1])
    all_ = new("ShaderNodeAddShader")
    link(both.outputs[0], all_.inputs[0])
    link(wet.outputs["Emission"], all_.inputs[1])
    frost = mixed(amount, new("ShaderNodeBsdfTransparent").outputs["BSDF"], all_.outputs[0])
    out = mixed(lit.outputs["Is Shadow Ray"], frost, new("ShaderNodeBsdfTransparent").outputs["BSDF"])
    link(out, new("ShaderNodeOutputMaterial").inputs["Surface"])
    vault.frost(stage, 1.0)


def _clear_glass(stage):
    """The lid's glass, all but clear (see GLASS)."""
    import bpy
    for node in bpy.data.materials["pod_glass"].node_tree.nodes:
        if node.type == "BSDF_TRANSPARENT":
            node.inputs["Color"].default_value = (*GLASS, 1.0)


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


def _only(stage, light, things, name):
    """A light that lights these things and nothing else (Cycles' light linking)."""
    import bpy
    lit = bpy.data.collections.new(name)
    for thing in things:
        lit.objects.link(thing)
    light.light_linking.receiver_collection = lit
    return lit


def _room_light(stage):
    """The room's light, as this shot has it (see TOP, GLANCE and FACE_LIGHT): a cold light that
    glances across the lid from low on the left and lights only the lid, so that the frost's
    crystals catch it and the floor round the pod stays black; and a faint cold light from over
    his head that lights only him (see `_lit_too`)."""
    stage.lit(stage.thing("Top"), TOP)
    glance = vault._unseen(stage.panel(colour="#dcecff", name="WakeGlance", **GLANCE), glints=False)
    _only(stage, glance, [stage.kept["set"]["lid"]], "WakeGlanceLit")
    face = vault._unseen(stage.panel(colour="#b9cfe8", name="WakeFace", **FACE_LIGHT), glints=False)
    stage.kept["face_lit"] = _only(stage, face, [], "WakeFaceLit")


def _lit_too(stage):
    """He is the one thing the faint light over his head lights, whatever frame he is in."""
    lit = stage.kept["face_lit"]
    if stage.pao is not None and stage.pao.name not in lit.objects:
        lit.objects.link(stage.pao)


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
    _frost(stage)
    _clear_glass(stage)
    # A look through the lid at his face crosses glass, frost and the mist of his breath, and the
    # light on his face then crosses the frost and glass again: past eight such crossings the
    # renderer gives up and calls it shadow, and his breath's mist laid a dark disc on his face.
    stage.scene.cycles.transparent_max_bounces = 16
    _hoop(stage)
    stage.kept["fog"] = _fog(stage)
    stage.kept["light"] = _readout_light(stage)
    _room_light(stage)
    # The dust over the lid is cold, as everything here is: the set's own, warm grey, caught the
    # light as specks of orange.
    stage.kept["motes"] = stage.paint("WakeDust", "#b4c3d2", rough=1.0)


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
    _lit_too(stage)
    vault.power(stage, _power(t))
    for (light, _), watts in zip(kept["pod_lights"], POD):
        stage.lit(light, watts * _power(t))
    # The pod's cyan glows a little in the crust of frost round the edges, and dies with it.
    stage.glows(kept["rime"], RIME * max(_power(t), LEFT))
    stage.glows(kept["strip"], STRIP * _power(t))
    stage.lit(kept["pod_lights"][3][0], 0.0)
    vault.lamp(stage, 0.0)
    vault.door(stage, 0.0)
    vault.lid(stage, 0.0)
    vault.vapour(stage, -1.0)
    places, sizes = fx.hang(MOTES, 5, (-0.25, -3.1, 1.45), (0.65, -2.6, 2.1), t, speed=0.02, size=(0.003, 0.006))
    stage.motes("WakeMotes", places, sizes, material=stage.kept["motes"])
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
