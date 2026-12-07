"""The keepers' plan for him, pinned to the locker's steel: red and cyan wash over it, its loose corner shivers in the rushing air, and the shadow of the hanging helmet swings across it and away up.

S08. An insert, square on from his eyeline, 50 mm: the crayon drawing (pictures.plan) fills two
thirds of the frame's height, sharp: a panda in a round helmet holding a green shoot, a dotted
way from him to a little grey pod on legs with a gold lamp on top, the blue Earth above him. The
camera does not move. Dust streams past it towards the broken corner, and its loose bottom
corner shivers. The cyan lamp on the helmet's bracket above blinks on the beat (f0, f15), with
the keepers' tick, and washes over it. The room's red throbs; and at f22 a beam goes across it,
throwing the shadow of the helmet, swinging in its bracket, over the paper and away up out of
the frame: where the next shot finds the helmet.

Cheats, as a cinema cheats. The locker's side is only a few fingers wider than the drawing
towards the hatch: here a riveted steel plate is put behind the drawing, so that steel fills the
frame round it. The drawing's own copy, with its loose corner, stands in for the set's, which is
flat. The lamps that wash it are this shot's own, where they fall best: the bracket's cyan from
above and in front of it, and the beam that throws the helmet's shadow from the red beacon's
side. The shadow is thrown by a shape of the helmet's size, which the camera does not see.
"""
import math

import numpy as np

from kit import fx
from kit.panda import mf

from .. import world
from ..sets import loft

FRAMES = 30
SET = "loft"
CUES = {"tick1": 0.000, "tick2": 0.625, "shadow": 0.917}
STILLS = (0.0, 0.08, 0.3, 0.625, 0.7, 0.83, 0.917, 1.0, 1.08, 1.2)

ALARM = 1.625                                # how long the alarm has been on as the shot begins: since S07 f156
BURST = 1.875                                # and how long since the pane burst: since S07 f150

# The drawing, as the set pins it (loft.NOTE): its middle, and its own ways: along it to our
# right, up it, and out of the steel towards us. It is pinned a little crooked.
MIDDLE = np.array(loft.NOTE[:3])
TILT = math.radians(loft.NOTE[4])
ACROSS = np.array([0.0, -math.cos(TILT), math.sin(TILT)])
UP = np.array([0.0, math.sin(TILT), math.cos(TILT)])
OUT = np.array([-1.0, 0.0, 0.0])
WIDE = loft.NOTE[3]

FAR = 0.8                                    # how far the camera is from it: so that it fills two thirds of the frame's height
LENS = 50.0


def _place(across, up, out=0.0):
    """A place given along the drawing, up it and out from it, in metres from its middle."""
    return MIDDLE + across * ACROSS + up * UP + out * OUT


# ---------------------------------------------------------------- the camera

def camera(t):
    eye = _place(0.0, 0.0, FAR)
    return dict(at=tuple(eye), look=tuple(MIDDLE + np.array([0.0, 0.0, 0.0])), lens=LENS, focus=tuple(MIDDLE), blur=4.0)


def act(t):
    return None


# ---------------------------------------------------------------- the dress

CORNER = 0.11                                # how far from its loose corner the paper is free of the steel
ROWS, COLUMNS = 18, 24


def _paper(t):
    """The drawing's corners, in its own terms (x along it, y up it from its top edge, z out of
    the steel), with its bottom corner on our right lifted off the steel and shivering in the
    air going past. Pinned along its top, the rest lies flat."""
    high = _HIGH
    x = np.linspace(-WIDE / 2, WIDE / 2, COLUMNS + 1)
    y = np.linspace(-high, 0.0, ROWS + 1)
    gx, gy = np.meshgrid(x, y)
    corner = np.array([WIDE / 2, -high])
    free = np.clip(1.0 - np.hypot(gx - corner[0], gy - corner[1]) / CORNER, 0.0, 1.0)
    # It lifts, and flutters: quick and small, never quite the same twice.
    lift = 0.011 + 0.006 * fx.noise(t, 7, 2.5) + 0.004 * math.sin(2 * math.pi * 13.0 * t) + 0.003 * fx.noise(t, 8, 9.0)
    curl = 0.006 * fx.noise(t, 9, 6.0)
    z = lift * free ** 2 + curl * free ** 3 + 0.0015
    # and as it lifts, its edge comes in a little towards the pin
    gx = gx - 0.006 * free ** 2 * (lift / 0.015)
    gy = gy + 0.004 * free ** 2 * (lift / 0.015)
    corners = np.stack([gx, gy, z], axis=-1).reshape(-1, 3)
    uv = np.stack([(np.linspace(0, 1, COLUMNS + 1)[None, :] + 0 * gy), (np.linspace(0, 1, ROWS + 1)[:, None] + 0 * gx)], axis=-1).reshape(-1, 2)
    k = np.arange(ROWS * (COLUMNS + 1)).reshape(ROWS, COLUMNS + 1)[:, :-1].reshape(-1)
    n = COLUMNS + 1
    tris = np.concatenate([np.stack([k, k + 1, k + n + 1], 1), np.stack([k, k + n + 1, k + n], 1)])
    return corners, tris, uv


_HIGH = 0.0                                  # how high the drawing is: found from the set's own, in `dress`


def _lay(stage, t):
    """The drawing's paper, this frame, with the picture on it."""
    corners, tris, uv = _paper(t)
    thing = stage.shape("drawing_plan", corners, tris)
    me = thing.data
    layer = me.uv_layers.get("UVMap") or me.uv_layers.new(name="UVMap")
    layer.data.foreach_set("uv", uv[tris.reshape(-1)].astype(np.float32).reshape(-1))
    return thing


def _plate(stage):
    """A steel plate on the locker's side, behind the drawing, riveted round its edges and down a
    seam: it fills the frame round the drawing with steel."""
    import bpy
    steel = bpy.data.materials["loft_steel"]
    x = 0.058                                                   # its face: just behind the drawing, on the locker's side
    y0, y1, z0, z1 = 0.66, 1.48, 3.1, 3.66
    corners = np.array([[x, y0, z0], [x, y1, z0], [x, y1, z1], [x, y0, z1], [x + 0.016, y0, z0], [x + 0.016, y1, z0], [x + 0.016, y1, z1], [x + 0.016, y0, z1]])
    tris = [(0, 3, 2), (0, 2, 1), (0, 1, 5), (0, 5, 4), (1, 2, 6), (1, 6, 5), (2, 3, 7), (2, 7, 6), (3, 0, 4), (3, 4, 7)]
    stage.shape("drawing_plate", corners, np.array(tris), material=steel)
    # Rivets: little domes in rows, along a seam above the drawing, one below it, and one down
    # each side, where the frame sees them.
    places = [(y, 3.527) for y in np.arange(0.72, 1.46, 0.045)] + [(y, 3.232) for y in np.arange(0.72, 1.46, 0.045)] \
        + [(0.8, z) for z in np.arange(3.27, 3.5, 0.045)] + [(1.34, z) for z in np.arange(3.27, 3.5, 0.045)]
    a = np.linspace(0.0, 2 * math.pi, 9)[:-1]
    corners, tris = [], []
    for y, z in places:
        k = len(corners)
        corners += [[x - 0.0045, y, z]] + [[x - 0.001, y + 0.006 * math.cos(b), z + 0.006 * math.sin(b)] for b in a]
        tris += [(k, k + 1 + (i + 1) % 8, k + 1 + i) for i in range(8)]
    stage.shape("drawing_rivets", np.array(corners), np.array(tris), material=bpy.data.materials["hatch_steel"])


def _caster(stage):
    """The shape that throws the helmet's shadow: as big as the helmet, round, its glass letting
    half the light through and its collar none. The camera does not see it."""
    import bpy
    a = np.linspace(0.0, 2 * math.pi, 33)[:-1]
    r, ring = 0.1, 0.076
    disc = np.vstack([[0.0, 0.0, 0.0], np.c_[ring * np.cos(a), ring * np.sin(a), np.zeros(32)]])
    glass = bpy.data.materials.new("drawing_caster_glass")
    tree = glass.node_tree
    tree.nodes.clear()
    out = tree.nodes.new("ShaderNodeOutputMaterial")
    half = tree.nodes.new("ShaderNodeMixShader")
    half.inputs["Fac"].default_value = 0.55
    tree.links.new(tree.nodes.new("ShaderNodeBsdfTransparent").outputs["BSDF"], half.inputs[1])
    tree.links.new(tree.nodes.new("ShaderNodeBsdfDiffuse").outputs["BSDF"], half.inputs[2])
    tree.links.new(half.outputs["Shader"], out.inputs["Surface"])
    inner = stage.shape("drawing_caster_glass", disc, np.array([(0, 1 + i, 1 + (i + 1) % 32) for i in range(32)]), material=glass)
    outline = np.vstack([np.c_[ring * np.cos(a), ring * np.sin(a), np.zeros(32)], np.c_[r * np.cos(a), r * np.sin(a), np.zeros(32)]])
    collar = stage.shape("drawing_caster_collar", outline, np.array([(i, 32 + i, 32 + (i + 1) % 32) for i in range(32)] + [(i, 32 + (i + 1) % 32, (i + 1) % 32) for i in range(32)]),
                         material=bpy.data.materials["loft_dark"])
    for thing in (inner, collar):
        thing.visible_camera = False
        thing.visible_glossy = False
        thing.visible_diffuse = False
    collar.parent = inner
    return inner


def dress(stage):
    import bpy
    from mathutils import Matrix
    global _HIGH
    kept = stage.kept["set"]
    note = stage.thing("loft_drawing_note")
    _HIGH = max(v.co.y for v in note.data.vertices) - min(v.co.y for v in note.data.vertices)
    stage.hide(note, True)
    paper = _lay(stage, 0.0)
    paper.data.materials.append(bpy.data.materials["loft_drawing_note"])
    paper.matrix_world = note.matrix_world.copy()
    _plate(stage)
    # The bracket's cyan lamp, above the drawing and in front of it, out of the frame.
    cyan = loft._unseen(stage.spot(at=tuple(_place(-0.05, 0.42, 0.55)), look=tuple(_place(0.0, -0.04, 0.0)), strength=0.0, colour=world.CYAN, cone=70.0, edge=0.9, size=0.03, name="DrawingCyan"))
    # The beam that sweeps across it, from the beacon's side, low and to our right, and the
    # shape of the helmet that it throws over the paper.
    beam = loft._unseen(stage.spot(at=tuple(_place(0.75, -0.35, 1.5)), look=tuple(MIDDLE), strength=0.0, colour=world.RED, cone=40.0, edge=0.6, size=0.02, name="DrawingBeam"))
    caster = _caster(stage)
    motes = stage.motes("drawing_motes", *_motes(0.0), material=kept["dust"])
    motes.visible_shadow = False
    stage.kept["shot"] = dict(paper=paper, cyan=cyan, beam=beam, caster=caster)


# ---------------------------------------------------------------- each frame

MOTES = 260


def _motes(t):
    """Dust streaming past between the camera and the drawing, towards the broken corner: to our
    left and a little up, quick, wobbling. Each crosses a box and comes round again."""
    rng = np.random.default_rng(37)
    low = np.array([-0.5, 0.65, 3.12])
    high = np.array([0.0, 1.5, 3.66])
    start = rng.uniform(low, high, (MOTES, 3))
    speed = rng.uniform(0.5, 1.1, MOTES)
    way = np.array([0.0, 0.94, 0.34])
    at = low + np.mod(start + way * (speed * t)[:, None] - low, high - low)
    at += 0.006 * np.sin(rng.uniform(0, 2 * math.pi, (MOTES, 3)) + 11.0 * t)
    return at, rng.uniform(0.0008, 0.0022, MOTES)


def _swing(t):
    """Where the helmet's shadow-thrower is: it swings in on its bracket from below and to our
    right, across the drawing, and away up and out of the frame. As a place along, up and out
    from the drawing's middle."""
    u = fx.smooth(t, CUES["shadow"] - 0.2, 0.42)
    along = fx.mix(0.2, -0.06, u) + 0.03 * math.sin(math.pi * u)
    up = fx.mix(-0.26, 0.36, u)
    return along, up


def tick(stage, t):
    s = stage.kept["shot"]
    loft.alarm(stage, ALARM + t)
    loft.crack(stage, 1.0)
    loft.burst(stage, BURST + t)
    loft.iris(stage, 0.0)
    loft.vent(stage, -1.0)
    loft.locker(stage, 0.0)
    loft.helmet(stage, False)
    loft.capsule(stage, False)
    loft.lantern(stage, 0.3, swing=-14.0 * math.cos(2 * math.pi * t / 2.3))
    _lay(stage, t)
    at, size = _motes(t)
    stage.motes("drawing_motes", at, size)

    # The cyan blink, on the beat: a quick flash, and a short fall.
    beat = (t * 24.0) % 15.0
    stage.lit(s["cyan"], 9.0 * math.exp(-beat / 2.2))

    # The red: the room's throb on the paper, and the beam going over it at the shadow's cue,
    # hard, throwing the helmet across it.
    throb = 0.5 + 0.5 * math.cos(4 * math.pi * (ALARM + t))
    sweep = mf.bump(t, CUES["shadow"] - 0.3, 0.6)
    stage.lit(s["beam"], 20.0 + 25.0 * throb + 260.0 * sweep)
    along, up = _swing(t)
    near = 0.3                                                  # how far out from the paper it swings, of the way to the beam
    beam = _place(0.75, -0.35, 1.5)
    on_paper = _place(along, up, 0.0)
    caster = s["caster"]
    where = on_paper + near * (beam - on_paper)
    facing = (beam - on_paper) / np.linalg.norm(beam - on_paper)
    from mathutils import Vector
    caster.matrix_world = Vector(facing).to_track_quat("Z", "Y").to_matrix().to_4x4()
    caster.location = tuple(where)
    stage.hide(caster, not (0.55 < t < 1.25))
