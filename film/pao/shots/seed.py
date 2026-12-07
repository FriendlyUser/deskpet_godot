"""His breath clears the frost from the capsule's glass: the seed, asleep for 5,000 years, and his face on the glass over it.

S06. The insert, composed as S01 (wake) is. There, his face under the pod's frosted lid, the
readout at the lower right and the pod's cyan strip along the bottom; here, the seed under the
capsule's frosted glass where his face was, the capsule's own cyan strip along the bottom, and
the big readout at the lower right, YEARS ASLEEP 5,000, in the pod's lettering. The same lens,
locked off, and no depth of field, as S01 has none.

The frost melts back from the middle in the 12 frames the pod's lid took, his breath rolling
down the glass and spilling round it. Then the seed holds: plump on its cradle, its shoot
curled over, its node ring; the strip pulsing slowly, as if breathing; its glow swelling with
each beat of his heart in the sound (f15 and f45). As the frost goes, his face comes on the
glass over it, faintly, as the glass mirrors it: his pale fur, and his dark eye patches either
side of the seed. A gold glint of the lantern slides on the glass.

Cheats, as a cinema cheats. Pao is not on the stage: the camera is where his chest would be,
looking up a little at the capsule held where S05 left it, as a close-up of a thing in someone's
paws is shot. His face on the glass is painted there: a jar this thin mirrors a face as a narrow
sliver. The glint is a card off to the camera's side that only the glass sees. The big readout is
props.years, brought close to the camera, as S01 brought the pod's.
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

# The camera, in the capsule's own terms (its foot at 0, +z up, +y towards Pao): a little under
# its foot and 0.61 m off, looking up 14 degrees past the seed, so that the seed sits where his
# face sat in S01, the strip runs along the bottom, and the lower right is left to the readout.
EYE = (0.0, 0.611, 0.0006)
AIM = (-0.09, -0.0073, 0.1239)
LENS = 50.0                         # S01's

# The big readout: where its case is in the picture, as the pod's is in S01 (from the left and
# from the top, as parts of the picture's width and height), and how far off it is brought.
READOUT = ((0.52, 0.985), (0.37, 0.98))
READOUT_OFF = 0.36

MELTS = 0.5                         # the frost goes from the middle in 12 frames, as the pod's did
FROST = (0.55, 0.3)                 # how much is left round the edges then (as in S01), and at the end (none: S07 has none)
STRIP = (0.75, 1.25, 2.4)           # the strip's pulse: dimmest, brightest, and how long a breath takes
GLOW = 1.3                          # how strongly the seed glows: less than in S05 and S07, so that it is seen round, this close
BEAT = 0.45                         # and how much more at each beat of the heart
EVERY = 1.25                        # his heart beats every 30 frames, as the score has it (score.py: "his heart, slow")
GHOST = (0.0, 0.2)                  # how much light his face gives back from the glass, at its palest: frosted (frost mirrors nothing), and clear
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


def _place():
    """The capsule's place in the set (4 x 4)."""
    return props._moved(*HELD) @ props._turn(0.0, 0.0, s05.HEADING)


def _in_set(p):
    """A place in the capsule's own terms, in the set."""
    return (_place() @ np.r_[np.asarray(p, float), 1.0])[:3]


def act(t):
    return None


def camera(t):
    return dict(at=tuple(_in_set(EYE)), look=tuple(_in_set(AIM)), lens=LENS)


def _basis():
    """The camera's right, ahead and up, in the set; and where it is."""
    cam = camera(0.0)
    at = np.array(cam["at"])
    ahead = props._unit(np.array(cam["look"]) - at)
    right = props._unit(np.cross(ahead, (0.0, 0.0, 1.0)))
    return right, ahead, np.cross(right, ahead), at


# ---------------------------------------------------------------- his face on the glass

def _face(n=256):
    """His face as the glass mirrors it: a pale round face, darker where his eye patches and
    nose are, palest on his muzzle; soft, as a reflection on a curved glass is. An n x n
    picture, as colour and how much of it shows (rows from the bottom up, as Blender has
    them)."""
    row, col = np.mgrid[0:n, 0:n]
    x = (col + 0.5) / n * 2.0 - 1.0
    y = (row + 0.5) / n * 2.0 - 1.0

    def inside(cx, cy, rx, ry, tilt=0.0, edge=0.12):
        a = math.radians(tilt)
        u = (x - cx) * math.cos(a) + (y - cy) * math.sin(a)
        v = -(x - cx) * math.sin(a) + (y - cy) * math.cos(a)
        far = np.sqrt((u / rx) ** 2 + (v / ry) ** 2)
        return np.clip((1.0 - far) / edge + 0.5, 0.0, 1.0)

    head = inside(0.0, 0.0, 0.9, 0.86)
    patches = np.maximum(inside(-0.4, 0.16, 0.2, 0.3, -28.0), inside(0.4, 0.16, 0.2, 0.3, 28.0))
    muzzle = inside(0.0, -0.36, 0.38, 0.27)
    # His nose and mouth fall on the bright seed, where a hole in the light reads as a blemish
    # on it, not as a face: the nose barely, the mouth not at all.
    nose = inside(0.0, -0.2, 0.12, 0.08)
    shows = head * (1.0 - patches) * (1.0 - 0.3 * nose) * (0.55 + 0.45 * muzzle)
    # Soft: a little blur, row by row and column by column.
    kernel = np.exp(-0.5 * (np.arange(-8, 9) / 3.0) ** 2)
    kernel /= kernel.sum()
    for axis in (0, 1):
        shows = np.apply_along_axis(lambda line: np.convolve(line, kernel, mode="same"), axis, shows)
    out = np.empty((n, n, 4), np.float32)
    out[..., :3] = (0.95, 0.9, 0.82)
    out[..., 3] = shows
    return out


def _ghost(stage, capsule):
    """His face on the glass: a thin skin just outside the glass, round its near side, that
    shows the picture of `_face` faintly, to the camera alone. It hangs from the capsule."""
    import bpy
    n, m = 33, 24
    a = np.radians(np.linspace(30.0, 150.0, n))           # round the side that faces the camera (+y)
    z = np.linspace(0.075, 0.235, m)
    top = 0.272 - props.RG                                # where the glass's dome begins
    r = np.where(z <= top, props.RG, np.sqrt(np.maximum(props.RG ** 2 - (z - top) ** 2, 1e-6))) + 0.0006
    corners = np.array([[r[j] * math.cos(a[i]), r[j] * math.sin(a[i]), z[j]] for j in range(m) for i in range(n)])
    uv = np.array([[1.0 - i / (n - 1), j / (m - 1)] for j in range(m) for i in range(n)])
    tris = []
    for j in range(m - 1):
        for i in range(n - 1):
            p, q = j * n + i, j * n + i + 1
            tris += [(p, q, q + n), (p, q + n, p + n)]
    tris = props._outwards(corners, tris, np.array([0.0, 0.0, 0.15]))
    picture = bpy.data.images.new("SeedGhost", 256, 256, alpha=True)
    picture.pixels.foreach_set(_face(256).ravel())
    picture.pack()
    mat = bpy.data.materials.new("SeedGhost")
    tree = mat.node_tree
    tree.nodes.clear()
    new, link = tree.nodes.new, tree.links.new
    texture = new("ShaderNodeTexImage")
    texture.image = picture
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
    # Round to the left of the glass, clear of his face's eye patch: it slides from about 0.19 to
    # 0.21 of the way across the picture.
    round_ = math.radians(-105.0 + 16.0 * fx.smooth(t, 0.0, 2.5) + 1.5 * s05.swing(t + SINCE))
    turn = np.array([[math.cos(round_), -math.sin(round_), 0.0], [math.sin(round_), math.cos(round_), 0.0], [0.0, 0.0, 1.0]])
    middle = near + turn @ (props._unit(out) * 0.6)          # near: the wall of the loft is just behind the camera
    face = props._unit(near - middle)
    across = props._unit(np.cross(face, (0.0, 0.0, 1.0)))
    up = np.cross(across, face)
    corners = [middle + across * sx * 0.05 + up * sy * 0.3 for sx, sy in ((-1, -1), (1, -1), (1, 1), (-1, 1))]
    corners = np.array([_in_set(c) for c in corners])
    stage.shape("SeedGlint", corners, props._outwards(corners, [(0, 1, 2), (0, 2, 3)], _in_set(near)))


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
    at = np.array([_in_set(p) for p in start + way * slows[:, None]])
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
    camera, as S01 brought the pod's."""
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
    case.matrix_world = props._matrix(put)


def dress(stage):
    kept = stage.kept["set"]
    capsule = kept["capsule"]
    props.shoot(stage, capsule)
    loft.capsule(stage, False)
    capsule["capsule"].matrix_world = props._matrix(_place())
    stage.hide(capsule["capsule"], False)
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
    capsule["capsule"].matrix_world = props._matrix(_place())
    stage.hide(capsule["capsule"], False)
    # The frost melts back from the middle of what we see, in 12 frames, his breath rolling down.
    near = _in_set((0.0, 0.3, 0.15))
    melted = fx.smooth(t, _at("breath"), MELTS)
    left, last = FROST
    k = 1.0 - (1.0 - left) * melted - (left - last) * fx.smooth(t, MELTS, FRAMES / 24.0 - MELTS)
    props.frost(stage, capsule, k=k, at=near)
    _breath(stage, t)
    # His face on the glass: not there on the frost, coming once the middle is clear.
    comes = fx.smooth(t, *FACE)
    stage.kept["ghost"].active_material.node_tree.nodes["Ghost"].inputs[1].default_value = GHOST[0] + (GHOST[1] - GHOST[0]) * comes
    # The strip and the readouts breathe; the seed's glow beats with the heart.
    low, high, takes = STRIP
    breathes = low + (high - low) * (0.5 - 0.5 * math.cos(2 * math.pi * t / takes))
    props.readout(stage, capsule, k=breathes)
    props.years(stage, capsule, k=1.0)
    props.glow(stage, capsule, k=GLOW + BEAT * heart(t, _at("heart")))
    _glint(stage, t)
