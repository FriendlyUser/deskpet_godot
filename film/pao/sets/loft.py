"""The loft: the highest cabin of the treehouse, right under the dome's steel crown, where the
last keepers lived. Pao climbs up to it, finds their drawings and the seed, and the dome fails
round him.

A crooked plank cabin, 5 x 6 m inside and 2.6 m to its eaves (loft.forma): its floor is z = 0
(z = 43 in the dome set), its middle is the origin, and its door and round window are on the -y
side, the camera's. The lantern hangs outside the window (props/lantern.forma), and it is the
room's light. Half the roof is gone and the back corner on +x has broken away: over them are the
crown, its ribs and the top ring of the dome's glass (sets/shell.forma, brought 43 m down), and
in that ring, across from the broken corner, the pane that fails (world.CRACK). Six drawings are
pinned along the +x wall at Pao's height, and before them, on a low table of its own, stands the
seed in its capsule: Pao behind it (PLACES["capsule"]) has the failing pane behind him, seen over
his shoulder through the broken corner (VIEWS["hug"]). The lantern's gold falls on that table
from above, so that his face over the seed is the room's bright place. Broad steps climb the -x
wall to a deck 2.4 m up, right under Airlock 00 (props/hatch.forma, mounted under the crown and
seen from below); on the deck stands the emergency locker, with the helmet and its pack in it,
and a seventh drawing, the keepers' plan (a panda in a helmet), pinned on its steel (PLACES["note"]).

    lantern(stage, k, swing=0.0)    the lantern: 1 burning, 0 out; and how far it has swung on its chain, in degrees
    alarm(stage, t, k=1.0)          the red beacons round the hatch, turning, t seconds after they come on; k how strongly
    crack(stage, k)                 cracks spreading over the failing pane: 0 none, 1 all over it
    burst(stage, t)                 the pane bursting outwards, t seconds after it goes, and the air streaming out after it
    iris(stage, open_)              Airlock 00: 0 shut, 1 open
    vent(stage, t)                  the last of the air rushing up and out through the open iris, t seconds after it opens
    locker(stage, open_)            the locker's door: 0 shut, 1 open
    helmet(stage, there)            the helmet and its pack in the locker (True), or gone from it (False)
    capsule(stage, there)           the seed in its capsule on its table (True), or gone from it (False)
    dust(stage, t)                  dust hanging in the air of the room, wandering

With the alarm on, the room is red: on the walls, and more on the deck, the capsule's table and
the face of whoever stands at either, while the lantern's gold still shows where it falls.

A shot calls them from its tick, every frame. Each sets what it changes from its arguments alone.
The helmet and the capsule are props.py's own (stage.kept["set"]["helmet"] and ["capsule"] are
their handles): a shot that has Pao wear the one or carry the other calls props.wear or
props.carry with that handle, after `helmet(stage, False)` or `capsule(stage, False)`.
"""
import math

import numpy as np

from kit import fx, sets

from .. import moves, pictures, props, sky, world

# The cabin's measurements, as in loft.forma.
W, D, HW = 5.0, 6.0, 2.6                    # the room inside: how wide (x), how deep (y), and how high its walls are
KX = 0.03                                   # how far its walls lean towards +x for each metre up
DZ = 2.4                                    # the deck's floor
HZ = 4.32                                   # the face of the hatch's plate, under the crown: the hatch is mounted there, upside down
HOOK = (0.0, -3.6, 2.555)                   # the end of the lantern's bracket, where its chain hangs from
FLAME = (-0.03, -3.58, 1.48)                # its flame, as it hangs still: about world.LANTERN, 43 m down
WINDOW = (0.0, -3.02, 1.45)                 # the middle of the round window
SPILL, SPILL_LOOK = (0.05, -2.86, 1.45), (1.0, 1.2, 0.6)   # the lantern's light through it: from where, and where to, as it hangs still
KEY, KEY_LOOK = (1.45, 0.72, 2.25), (1.8, 1.45, 0.75)     # and its gold as it falls on the capsule's table from above, on Pao's face behind it
DOOR = (1.2, -3.02, 0.0)                    # the middle of the doorway, on the floor
LOCKER = (0.6, 1.36)                        # the middle of the locker's floor, on the deck
SHELF = DZ + 0.62                           # the top of the locker's shelf: the helmet sits on it, the pack under it
STAND = (1.55, 1.2, 0.45)                   # the top of the capsule's little table (TX, TY, TH in loft.forma)
PANE = (7.62, 7.62, 3.63)                   # the middle of the pane that fails (world.CRACK), as the shell is brought here
BEACONS = ((1.175, 2.035), (-2.035, 1.175), (-1.175, -2.035), (2.035, -1.175))   # the alarm beacons round the hatch, as in loft.forma
BLUE_AIR = "#46679e"                        # the dome's air, lit by the Earth: it glows through every gap
RED_AIR = "#3a1220"                         # and lit by the alarm, darker: the red is in the room, and the dark round it makes it burn
FILL_AT, FILL_LOOK = (0.0, 0.0, 4.05), (0.0, 0.0, 0.0)      # the dome's light from above, through the roof: from where, and where to
# The red the room throws back, from over the deck's front corner by the capsule's table: it
# falls on the deck, on the table and on the face of whoever stands at either, and leaves the
# walls darker, so that it is not flat. So much of it, and so much more as the beams go round
# (watts): enough that the room is red even while the lantern still burns.
RED_AT, RED_LOOK, RED_SIZE = (1.4, 0.3, 3.9), (1.3, 0.9, 0.6), 2.2
RED_FILL = (220.0, 140.0)
ALARM_SPOT = 3000.0                         # how strong each beacon's beam is (watts)
BEAM_DOWN = 32.0                            # and how far below level it points (degrees): low enough to reach a face across the deck
FILL = "#8ea7d0"                            # the dome's light from above, through the roof
DOOR_BLUE = 160.0                           # how strong the blue is that comes in at the door (watts)
EARTH_BLUE = 0.45                           # and the Earth's light, low through the gaps at the back
THICK = 0.55                                # how thick the air is before the pane goes
STARS = 12.0                                # how bright the stars are
FLAME_GLOWS, GLASS_GLOWS = 60.0, 4.0        # how brightly the lantern's flame and its glass show: as in the dome set
KEY_GLOWS = 35.0                            # how strong its gold is at the capsule's table (watts)
SPACE = 5.3                                 # just over the crown's hole for Airlock 00: what is seen through it from here on

# The drawings along the +x wall, from the back of the room to the front: which (pictures.NAMES),
# where along the wall (y), how high their middle is, how wide they are, and how crooked (degrees).
DRAWINGS = (("keepers", 1.86, 1.13, 0.62, -2.5), ("seed", 1.14, 1.19, 0.58, 1.8), ("panda_helmet", 0.43, 1.1, 0.64, -1.2),
            ("pod", -0.28, 1.17, 0.6, 2.2), ("earth", -0.98, 1.1, 0.62, -1.6), ("bamboo", -1.68, 1.16, 0.58, 3.0))
# One more, pinned on the locker's steel, on its side towards the steps: its middle, how wide it
# is, and how crooked.
NOTE = (0.055, 1.07, DZ + 0.98, 0.28, 6.0)

# Where things are, and where Pao goes. Each is dict(at=(x, y, z), heading=degrees) or a place;
# a heading of 0 faces the camera's side (-y), 90 faces +x (the drawings), 180 the back wall.
PLACES = {
    "porch": dict(at=(1.2, -4.3, 0.0), heading=180.0),             # on the porch, before the door, facing in
    "door": dict(at=(1.2, -3.1, 0.0), heading=180.0),              # in the doorway, facing into the room
    "middle": dict(at=(0.35, -1.3, 0.0), heading=180.0),           # in the room, before the deck, facing the back wall
    "wall": dict(at=(1.55, 0.25, 0.0), heading=90.0),              # before the drawings, facing them
    "capsule": dict(at=(1.98, 1.5, 0.0), heading=-58.0),           # behind the capsule's table, facing it (and the room), the failing pane behind him
    "capsule_at": STAND,                                           # where the capsule stands: the middle of its foot
    "ramp_foot": dict(at=(-2.02, -2.55, 0.0), heading=180.0),      # at the foot of the steps, facing up them, his back to the wall
    "ramp_top": dict(at=(-2.0, 0.3, DZ), heading=90.0),             # on the landing at their top, facing the deck
    "deck": dict(at=(0.0, 0.0, DZ), heading=0.0),                  # on the yellow ring right under the hatch: where he jumps from
    "locker": dict(at=(0.42, 0.32, DZ), heading=180.0),            # on the deck before the locker, facing it
    "helmet_at": (LOCKER[0], LOCKER[1], SHELF + 0.33),             # the middle of the helmet's bubble as it sits in the locker
    "hatch": dict(at=(0.0, 0.0, HZ - 0.135), heading=0.0),         # the middle of the iris: what he jumps up through
    "note": NOTE[:3],                                              # the middle of the drawing pinned on the locker
    "lantern": FLAME,                                              # the lantern's flame, outside the window
    "window": WINDOW,
    "crack": PANE,                                                 # the middle of the pane that fails
}


def _unseen(light, glints=True):
    """A light that lights the set, but is not itself seen by the camera (nor, unless it
    `glints`, in the glass)."""
    light.visible_camera = False
    light.visible_glossy = glints
    light.visible_transmission = False
    return light


def _rgb(hue):
    """A colour as on a screen ("#ffcc66") as three numbers from 0 to 1, to mix."""
    text = hue.lstrip("#")
    return tuple(int(text[i:i + 2], 16) / 255 for i in (0, 2, 4))


def _hex(rgb):
    """Three numbers from 0 to 1 as a colour on a screen."""
    return "#%02x%02x%02x" % tuple(int(round(255 * min(1.0, max(0.0, c)))) for c in rgb)


def _air(stage, hue=None, thick=None):
    """Changes the air that stage.air made, for this frame: its colour, and how thick it is. The
    kit gives no way to, so this reaches into the nodes that stage.air keeps."""
    from kit.stage import colour
    if hue is not None:
        stage._nodes["air"].inputs["B"].default_value = colour(hue)
    if thick is not None:
        stage._nodes["thick"].inputs[1].default_value = thick


def _ring(name):
    """Which ring of the dome a part of shell.forma is in (rib<ring>_<k>, glass_up<ring>_<k>,
    glass_dn<ring>_<k>), or None if it is not a rib or a pane."""
    parts = name.split(".")[0].split("_")
    if parts[0].startswith("rib") and parts[0][3:].isdigit():
        return int(parts[0][3:])
    if parts[0] == "glass" and len(parts) > 1 and parts[1][2:].isdigit():
        return int(parts[1][2:])
    return None


def _open_crown(cap, hole=1.3):
    """Takes out the faces that close the hole at the top of the dome's crown cap, where
    Airlock 00 opens to the sky: shell.forma means a hole there, but its revolve comes with the
    hole capped over."""
    import bmesh
    bm = bmesh.new()
    bm.from_mesh(cap.data)
    shut = [f for f in bm.faces if all(math.hypot(v.co.x, v.co.y) < hole for v in f.verts)]
    bmesh.ops.delete(bm, geom=shut, context="FACES")
    bm.to_mesh(cap.data)
    bm.free()


def _wall_x(z):
    """How far out the inside of the +x wall is at a height: it leans."""
    return W / 2 + 0.0025 + KX * z


def _aim_at(thing, at, look):
    """Points a light (a spot) from a place at another. The kit's own way of doing it is only
    for a light it is making."""
    from mathutils import Matrix, Vector
    way = Vector(look) - Vector(at)
    thing.matrix_world = Matrix.Translation(Vector(at)) @ way.to_track_quat("-Z", "Y").to_matrix().to_4x4()


def _middle_of(thing, material):
    """The middle of the faces of a thing that wear a material, in the set."""
    slots = {i for i, slot in enumerate(thing.material_slots) if slot.material and slot.material.name.split(".")[0] == material}
    pts = [list(thing.matrix_world @ thing.data.vertices[v].co) for p in thing.data.polygons if p.material_index in slots for v in p.vertices]
    return tuple(float(v) for v in np.mean(pts, axis=0))


def _hung(y, z, tilt, out=0.006):
    """Where a drawing hangs on the +x wall: a 4 x 4 matrix (as rows) for the middle of its top
    edge, its own x along the wall (towards -y, as we see it from the room), its y up the wall
    (which leans), and its z out of the wall, into the room. `tilt` turns it crooked."""
    up = np.array([KX, 0.0, 1.0]) / math.hypot(KX, 1.0)
    across = np.array([0.0, -1.0, 0.0])
    a = math.radians(tilt)
    across, up = math.cos(a) * across + math.sin(a) * up, -math.sin(a) * across + math.cos(a) * up
    facing = np.cross(across, up)
    at = np.array([_wall_x(z) - out, y, z])
    return np.array([[across[0], up[0], facing[0], at[0]], [across[1], up[1], facing[1], at[1]], [across[2], up[2], facing[2], at[2]], [0, 0, 0, 1.0]])


def build(stage):
    import bpy
    from mathutils import Matrix, Vector

    loft = stage.bring(sets.made("pao/sets/loft.forma"), name="loft_set")
    shell = stage.bring(sets.made("pao/sets/shell.forma"), name="loft_shell", at=(0.0, 0.0, -world.LOFT_FLOOR))
    # The hatch is turned over about x, its face down: so its lettering reads, seen from below,
    # by a camera on our side (-y) looking up at it, as most do.
    hatch = stage.bring(sets.made("pao/props/hatch.forma"), name="loft_hatch", at=(0.0, 0.0, HZ), turn=(180.0, 0.0, 0.0))
    rig = stage.bring(sets.made("pao/props/lantern.forma"), name="loft_lantern", at=(HOOK[0] - 0.9, HOOK[1], HOOK[2] - 3.0))
    helm = props.helmet(stage)
    seed = props.capsule(stage)
    stage.scene.cycles.transparent_max_bounces = 24          # the streaming mist is many veils deep

    # ---- the cabin: boards gone grey with age, dust over everything
    stage.paint("loft_board", "#6c5a49", rough=0.92)
    stage.mottle("loft_board", "#8b8274", scale=1.6, detail=5, bump=0.12, stretch=(1, 1, 7), sharp=0.4)
    stage.paint("loft_plank", "#5e4a3a", rough=0.9)
    stage.mottle("loft_plank", "#8a8172", scale=1.2, detail=6, bump=0.1, stretch=(1, 6, 1), sharp=0.35, rough=1.0)
    stage.paint("loft_wood", "#76604a", rough=0.85)
    stage.mottle("loft_wood", "#594634", scale=3.0, detail=5, bump=0.08, stretch=(1, 1, 5), sharp=0.45)
    stage.paint("loft_beam", "#45372b", rough=0.9)
    stage.mottle("loft_beam", "#6e665b", scale=1.4, detail=5, bump=0.15, stretch=(6, 6, 1), sharp=0.4)
    stage.paint("loft_bark", world.BARK, rough=0.95)
    stage.mottle("loft_bark", "#2f261f", scale=2.5, detail=6, bump=0.5, stretch=(1, 1, 5), sharp=0.5, rough=1.0)
    stage.paint("loft_linen", "#bdb5a1", rough=0.95, sheen=0.3)
    stage.mottle("loft_linen", "#9b937f", scale=4.0, detail=4, sharp=0.3)
    stage.paint("loft_cloth", "#59606a", rough=1.0, sheen=0.4)
    stage.mottle("loft_cloth", "#4a4f57", scale=6.0, detail=3, sharp=0.5)
    stage.paint("loft_iron", "#1d1b1a", rough=0.6, metal=0.8)
    stage.mottle("loft_iron", world.RUST, scale=6.0, detail=5, sharp=0.55, rough=0.9)
    stage.paint("loft_steel", "#7d838b", rough=0.45, metal=0.8)
    stage.mottle("loft_steel", "#5b5e62", scale=3.0, detail=5, sharp=0.45, rough=0.7)
    stage.paint("loft_dark", "#25272b", rough=0.6, metal=0.5)
    stage.paint("loft_tin", "#8a8b8c", rough=0.5, metal=0.7)
    stage.mottle("loft_tin", world.RUST, scale=5.0, detail=5, sharp=0.6, rough=0.9)
    stage.paint("loft_clay", "#8a6650", rough=0.9)
    stage.paint("loft_dry", world.BONE, rough=0.9)
    stage.paint("loft_paint", "#a9a291", rough=0.75)
    stage.mottle("loft_paint", "#7d6a55", scale=5.0, detail=5, sharp=0.55)
    stage.paint("loft_yellow", "#c99a1c", rough=0.6)
    stage.mottle("loft_yellow", "#8c7a4e", scale=4.0, detail=5, sharp=0.5)
    stage.glass("loft_jar", "#e3efe9", kind="thin")
    for i in range(4):
        stage.glow("loft_beacon_%d" % i, world.RED, 0.0, lights=False)

    # ---- the dome: from up here only its top rings are seen, so the rest, and its foot, are left out
    for name, thing in shell.items():
        ring = _ring(name)
        if (ring is not None and ring < 4) or name.startswith("foot_wall"):
            stage.hide(thing)
    stage.paint("dome_rib", "#4a4d52", rough=0.6, metal=0.7)
    stage.mottle("dome_rib", "#3a3430", scale=0.6, detail=3, sharp=0.3, rough=0.8)
    stage.paint("dome_crown", "#3f4247", rough=0.55, metal=0.45)        # seen from under it, by what light bounces up
    stage.mottle("dome_crown", "#2c2b2a", scale=0.8, detail=5, bump=0.1, sharp=0.4, rough=0.75)
    pane = shell[world.CRACK]
    _open_crown(shell["crown_cap"])

    # ---- Airlock 00, its steel in the same weather; its red lamps dark until the alarm. It is seen
    # from below, lit only by what bounces up from the room: steel as bright as a mirror would
    # show only the dark round it, so it is painted, dull.
    stage.paint("hatch_steel", "#7a8088", rough=0.5, metal=0.4)
    stage.mottle("hatch_steel", "#55585c", scale=2.5, detail=5, sharp=0.45, rough=0.7)
    stage.paint("hatch_paint_yellow", "#d7aa2a", rough=0.6)
    stage.paint("iris_blade", "#6d737b", rough=0.5, metal=0.35)
    stage.mottle("iris_blade", "#4d5157", scale=3.0, detail=5, sharp=0.45, rough=0.7)
    lamps = stage.glow("hatch_lamp_red", world.RED, 0.0, lights=False)
    blades = sorted((thing for name, thing in hatch.items() if name.startswith("iris_blade") and thing.type == "MESH"), key=lambda o: o.name)
    for blade in blades:
        blade.rotation_mode = "QUATERNION"

    # ---- the lantern: its own bracket is left out (loft.forma has one on the wall); its flame and
    # its glass show lit, as the dome set shows them, and a lamp at the flame gives the light
    stage.hide(rig["lantern_bracket"])
    flame = stage.glow("lantern_flame", world.GOLD, FLAME_GLOWS, lights=False)
    glass = stage.glow("lantern_glass", world.GOLD, GLASS_GLOWS, lights=False)
    stage.paint("lantern_iron", "#1c1a19", rough=0.55, metal=0.85)
    bpy.context.view_layer.update()
    swung = [thing for name, thing in rig.items() if name and thing.type == "MESH" and name != "lantern_bracket"]
    rest = [(thing, thing.matrix_world.copy()) for thing in swung]

    # ---- the helmet on its shelf in the locker, the pack under it; the capsule on its table
    for key in ("hose",):
        stage.hide(helm[key])
    props.visor(stage, helm, k=0.7, text="O2 100")

    # ---- the drawings, pinned to the +x wall (each has its pin drawn on it): each hangs from its
    # top edge, so that it can lift
    drawings = []
    for name, y, z, wide, tilt in DRAWINGS:
        thing = stage.picture("loft_drawing_" + name, pictures.made(name), at=(0.0, 0.0, 0.0), wide=wide, turn=(0.0, 0.0, 0.0), glows=0.05)
        high = max(v.co.y for v in thing.data.vertices) * 2
        thing.data.transform(Matrix.Translation((0.0, -high / 2, 0.0)))
        top = _hung(y, z + high / 2, tilt)
        thing.matrix_world = Matrix(top.tolist())
        drawings.append((thing, top))
    # And one more, pinned on the locker's steel where a child could reach, a little over the
    # helmet stencilled there: the keepers' plan for him (S08), the panda in his helmet with the
    # shoot, the dotted line to the pod, and the Earth. It says what the locker is for, to Pao.
    note = stage.picture("loft_drawing_note", pictures.made("plan"), at=(0.0, 0.0, 0.0), wide=NOTE[3], turn=(0.0, 0.0, 0.0), glows=0.05)
    high = max(v.co.y for v in note.data.vertices) * 2
    note.data.transform(Matrix.Translation((0.0, -high / 2, 0.0)))
    a = math.radians(NOTE[4])
    across, up = Vector((0.0, -math.cos(a), math.sin(a))), Vector((0.0, math.sin(a), math.cos(a)))   # on the -x side, crooked
    facing, top = across.cross(up), Vector(NOTE[:3]) + up * (high / 2)
    note.matrix_world = Matrix([(across[i], up[i], facing[i], top[i]) for i in range(3)] + [(0.0, 0.0, 0.0, 1.0)])

    # ---- light. Two states, which the controls blend: the lantern's gold, warm and low through
    # the window, with the dome's cold blue through the gaps, the door and the roof; and the
    # alarm's red, hard, sweeping from the crown.
    lamp = _unseen(stage.lamp(at=FLAME, strength=0.0, colour=world.GOLD, size=0.03, name="LoftLantern"))
    # The heart of the film is played at the capsule's table, at the back of the room, far from
    # the window: the lantern's gold is brought round to fall on it from above, as a painter
    # would, so that Pao's face over the capsule is lit warm and the table is the room's bright
    # place.
    key = _unseen(stage.spot(at=KEY, look=KEY_LOOK, strength=0.0, colour=world.GOLD, cone=62.0, edge=0.85, size=0.35, name="LoftKey"))
    spill = _unseen(stage.panel(at=SPILL, look=SPILL_LOOK, strength=0.0, colour=world.GOLD, size=(1.3, 1.1), name="LoftSpill"))
    earth = stage.sun(at=tuple(100.0 * v for v in sky.EARTH), strength=EARTH_BLUE, colour=world.EARTHLIGHT, soft=14.0, name="LoftEarth")
    door_ = _unseen(stage.panel(at=(1.2, -4.9, 1.7), look=(1.2, -2.0, 0.7), strength=DOOR_BLUE, colour=world.EARTHLIGHT, size=(2.0, 2.4), name="LoftDoorBlue"))
    fill = _unseen(stage.panel(at=FILL_AT, look=FILL_LOOK, strength=0.0, colour=FILL, size=(W, D), name="LoftFill"), glints=False)
    red = []
    for i in (0, 2):
        bx, by = BEACONS[i]
        # wide and soft, so that as it goes round it catches a face on the deck, not only its boards
        red.append(_unseen(stage.spot(at=(bx, by, HZ - 0.1), look=(bx, by, 0.0), strength=0.0, colour=world.RED, cone=60.0, edge=0.5, size=0.04, name="LoftAlarm%d" % i)))
    # The red the room throws back up at the crown, so that the airlock shows over the deck: a
    # panel facing up, under the hatch and over Pao's head, that lights nothing below it.
    red_glow = _unseen(stage.panel(at=(0.0, 0.0, HZ - 0.4), look=(0.0, 0.0, HZ + 2.0), strength=0.0, colour=world.RED, size=(3.2, 3.2), name="LoftAlarmGlow"), glints=False)
    sky.earth(stage, light=0.0)
    sky.stars(stage, bright=STARS)
    # Beyond Airlock 00, space: black, with stars. The stage's own sky lies beyond the dome's air,
    # which colours it (blue, and red with the alarm); this lies nearer than the air begins, so
    # that through the open iris the sky is black, as it should be.
    a = np.linspace(0.0, 2 * math.pi, 49)[:-1]
    rim = np.c_[1.4 * np.cos(a), 1.4 * np.sin(a), np.full(48, SPACE)]
    space = stage.shape("loft_space", np.vstack([[0.0, 0.0, SPACE], rim]), np.array([(0, 1 + (i + 1) % 48, 1 + i) for i in range(48)]),
                        material=_space(stage, "LoftSpace"))
    space.visible_shadow = False
    stage.air(BLUE_AIR, start=5.0, depth=40.0, thick=THICK)
    stage.bloom(0.45, over=1.0, size=0.55)

    # ---- the effects: dust, the stream of air when the pane goes, its cracks and its shards
    dust_ = _glints(stage, "LoftDust", "#8f846e")
    mist = _mist(stage, "LoftMist")
    jet = _mist(stage, "LoftJet", glows=0.45)
    shard = stage.paint("LoftShard", "#dceaf5", rough=0.08, metal=0.3, glow="#e6f2ff", glows=1.6)     # they glint as they go, against the black
    paper = stage.paint("LoftPaper", "#d6ccb2", rough=0.9)
    stage.mottle(paper, "#b3a685", scale=12.0, detail=4, sharp=0.3)
    cracks = stage.glow("LoftCrack", "#f4f8ff", 2.2, lights=False)
    frost = stage.paint("LoftFrost", "#dfe8f0", rough=0.5, glow="#dce8ff", glows=0.0, see=0.0)
    frame = _pane_frame(pane)
    beams = [stage.shaft("LoftBeam%d" % i, at=(0.0, 0.0, HZ), look=(0.0, 0.0, 0.0), wide=1.4, hue=world.RED, strength=0.0, narrow=0.1) for i in (0, 2)]

    for name, material in (("LoftDust", dust_), ("LoftGust", dust_), ("LoftMist", mist), ("LoftJet", jet), ("LoftVent", jet), ("LoftShards", shard), ("LoftPapers", paper),
                           ("LoftCracks", cracks), ("LoftFrost", frost)):
        thing = stage.shape(name, np.zeros((3, 3)) + [0.0, 0.0, -60.0], np.array([[0, 1, 2]]), material=material)
        thing.visible_shadow = name in ("LoftPapers",)
    loft["loft_locker_door"].rotation_mode = "QUATERNION"

    kept = dict(loft=loft, shell=shell, hatch=hatch, rig=rig, helmet=helm, capsule=seed, pane=pane, frame=frame,
                rest=rest, flame=flame, glass=glass, flame_at=_middle_of(rig["lantern"], "lantern_flame"), lamp=lamp, spill=spill, key=key, earth=earth, door=door_, fill=fill, red=red, red_glow=red_glow, lamps=lamps, blades=[(b, b.rotation_quaternion.copy()) for b in blades],
                beacons=[bpy.data.materials["loft_beacon_%d" % i] for i in range(4)], beams=beams,
                leaf=loft["loft_locker_door"], leaf_rest=loft["loft_locker_door"].rotation_quaternion.copy(),
                drawings=drawings, dust=dust_, mist=mist, shard=shard, paper=paper, cracks=cracks, frost=frost,
                lines=_cracks(frame), shards=_shards(frame), papers=_papers(), puffs=_puffs(frame), jets=_jets(frame), gust=_gust(frame), vents=_vents())
    stage.kept["set"] = kept
    lantern(stage, 1.0)
    alarm(stage, -1.0)
    crack(stage, 0.0)
    burst(stage, -1.0)
    iris(stage, 0.0)
    vent(stage, -1.0)
    locker(stage, 0.0)
    helmet(stage, True)
    capsule(stage, True)
    dust(stage, 0.0)
    return kept


# ---------------------------------------------------------------- the pane, and what goes out through it

def _pane_frame(pane):
    """The failing pane as the stage has it: its middle, the way into the dome from it (inwards),
    two ways along it (across it, level, and up it, towards the crown), its outline in those
    terms (corners, anticlockwise), and how far its inner face is from its middle."""
    from scipy.spatial import ConvexHull
    pts = np.array([list(pane.matrix_world @ v.co) for v in pane.data.vertices])
    middle = pts.mean(axis=0)
    _, _, vt = np.linalg.svd(pts - middle)
    inward = vt[2]
    if np.dot(inward, np.array([0.0, 0.0, -world.LOFT_FLOOR]) - middle) < 0:
        inward = -inward
    across = np.cross(inward, [0.0, 0.0, 1.0])
    across /= np.linalg.norm(across)
    up = np.cross(across, inward)
    flat = np.stack([(pts - middle) @ across, (pts - middle) @ up], axis=1)
    outline = flat[ConvexHull(flat).vertices]
    return dict(middle=middle, inward=inward, across=across, up=up, outline=outline, inner=float(((pts - middle) @ inward).max()))


def _inside(outline, p):
    """Whether places (n, 2) are inside a convex outline (anticlockwise corners)."""
    p = np.atleast_2d(p)
    a, b = outline, np.roll(outline, -1, axis=0)
    side = (b[None, :, 0] - a[None, :, 0]) * (p[:, None, 1] - a[None, :, 1]) - (b[None, :, 1] - a[None, :, 1]) * (p[:, None, 0] - a[None, :, 0])
    return (side >= 0).all(axis=1)


def _cracks(frame, seed=5):
    """The cracks over the pane, in its own terms: segments from a place to a place, each with
    when it begins to run as `crack` goes from 0 to 1, and how wide it is. A star of nearly
    straight rays runs out from where it gives, to the edge of the pane, and rings join one ray
    to the next: a spider's web, as glass breaks, that reads as one bright shape from far off."""
    rng = np.random.default_rng(seed)
    outline = frame["outline"]
    hit = np.array([0.0, GIVES * (outline[:, 1].max() - outline[:, 1].min())])
    far = np.max(np.linalg.norm(outline - hit, axis=1))
    out = []

    def when(p, late=0.0):
        return late + 0.55 * np.linalg.norm(p - hit) / far        # it runs out from where it gave

    def width(p, wide):
        return wide * max(0.4, 1.0 - 0.7 * np.linalg.norm(p - hit) / far)   # and thins as it goes

    def clip(p, q):
        """The part of a segment that is on the pane."""
        if _inside(outline, q)[0]:
            return q, False
        lo, hi = 0.0, 1.0
        for _ in range(12):
            mid = (lo + hi) / 2
            lo, hi = (mid, hi) if _inside(outline, p + (q - p) * mid)[0] else (lo, mid)
        return p + (q - p) * lo, True

    rays = []
    n = 14
    for i in range(n):
        a = 2 * math.pi * (i + rng.uniform(-0.28, 0.28)) / n
        way = np.array([0.6 * math.cos(a), math.sin(a)])
        way /= np.linalg.norm(way)
        p, line = hit.copy(), [hit.copy()]
        for k in range(40):
            way = way + rng.normal(0.0, 0.1, 2)
            way /= np.linalg.norm(way)
            q, edge = clip(p, p + way * rng.uniform(0.18, 0.34))
            out.append((p, q, when(p), width(p, 0.08)))
            if k > 1 and rng.uniform() < 0.12:                    # now and then a short branch
                turn = rng.choice([-1, 1]) * rng.uniform(0.45, 0.8)
                c, s = math.cos(turn), math.sin(turn)
                b = np.array([c * way[0] - s * way[1], s * way[0] + c * way[1]])
                r, _ = clip(q, q + b * rng.uniform(0.2, 0.5))
                out.append((q, r, when(q, 0.04), width(q, 0.045)))
            line.append(q)
            p = q
            if edge:
                break
        rays.append(np.array(line))
    # Rings round where it gave: from each ray to the next, at about the same distance out,
    # each a little bent, and not all of them there.
    for m, r in enumerate((0.13, 0.3, 0.55, 0.9, 1.35, 1.9)):
        for i in range(n):
            ends = []
            for line in (rays[i], rays[(i + 1) % n]):
                d = np.linalg.norm(line - hit, axis=1)
                j = int(np.argmin(np.abs(d - r * rng.uniform(0.88, 1.12))))
                ends.append(line[j] if abs(d[j] - r) < 0.35 * r + 0.05 else None)
            if ends[0] is None or ends[1] is None or rng.uniform() > 0.78:
                continue
            mid = 0.5 * (ends[0] + ends[1])
            mid = hit + (mid - hit) * rng.uniform(0.9, 1.06)
            if not (_inside(outline, mid)[0] and _inside(outline, ends[0])[0] and _inside(outline, ends[1])[0]):
                continue
            late = 0.32 + 0.1 * m + rng.uniform(0.0, 0.06)
            out.append((ends[0], mid, late, width(mid, 0.055)))
            out.append((mid, ends[1], late, width(mid, 0.055)))
    return out


def _shards(frame, seed=9, n=90):
    """The pane in pieces, as it bursts: triangles over its outline, each thrown outwards (away
    from the dome's middle) and a little across, spinning. Their corners are kept from their own
    middles, so that each can be turned about it."""
    from scipy.spatial import Delaunay
    rng = np.random.default_rng(seed)
    outline = frame["outline"]
    low, high = outline.min(axis=0), outline.max(axis=0)
    inner = rng.uniform(low, high, (n * 4, 2))
    inner = inner[_inside(outline, inner)][:n]
    edge = np.concatenate([outline + (np.roll(outline, -1, axis=0) - outline) * f for f in (0.0, 0.25, 0.5, 0.75)])
    flat = np.concatenate([edge, inner])
    tris = Delaunay(flat).simplices
    corners = frame["middle"] + flat[:, :1] * frame["across"] + flat[:, 1:] * frame["up"]
    pieces = corners[tris]                                               # (m, 3, 3)
    middles = pieces.mean(axis=1)
    m = len(tris)
    axis = rng.normal(size=(m, 3))
    axis /= np.linalg.norm(axis, axis=1, keepdims=True)
    throw = -frame["inward"][None, :] * rng.uniform(2.0, 6.5, (m, 1)) + frame["across"][None, :] * rng.normal(0, 0.9, (m, 1)) + frame["up"][None, :] * rng.normal(0.4, 0.9, (m, 1))
    return dict(middle=middles, offset=pieces - middles[:, None, :], throw=throw, axis=axis, spin=rng.uniform(1.5, 7.0, m) * 2 * math.pi,
                life=rng.uniform(1.6, 3.2, m))


def _bezier(a, b, c, u):
    """Places along a curve from a, bent towards b, to c, at u from 0 to 1 (arrays: (n, 3) and (n,))."""
    u = u[:, None]
    return (1 - u) ** 2 * a + 2 * u * (1 - u) * b + u * u * c


def _towards_hole(rng, frame, n, spread=0.85):
    """Where n things leaving the room pass on their way out (the broken corner), and the places
    in the hole they go out through."""
    gate = np.array([1.95, 2.55, 2.2]) + rng.uniform(-1, 1, (n, 3)) * np.array([0.65, 0.45, 0.55])
    outline = frame["outline"]
    low, high = outline.min(axis=0), outline.max(axis=0)
    pick = rng.uniform(low, high, (n * 6, 2))
    pick = pick[_inside(outline, pick)][:n] * spread
    hole = frame["middle"] + pick[:, :1] * frame["across"] + pick[:, 1:] * frame["up"]
    return gate, hole


GIVES = -0.06                               # where the pane gives, above its middle, as a part of its height: where the room sees it best
PUFFS = 0.03                                # one more puff of mist so often, while the air streams out
RUSH = 0.35                                 # after the first rush, when the whole room clouds over


def _puffs(frame, seed=13, rush=90, table=500):
    """The mist the air makes as it rushes out: puffs, born all over the room, drawn faster and
    faster through the broken corner and out at the hole; and bigger ones in the dome's air round
    the cabin, going over it straight to the hole. The first `rush` of them are born at once,
    thick; then one every PUFFS seconds, for ever, each like one of the `table` that follow."""
    rng = np.random.default_rng(seed)
    n = rush + table
    inside = rng.uniform((-2.3, -2.7, 0.3), (2.3, 2.7, 3.0), (n, 3))
    around = rng.uniform((-5.0, -5.5, 0.5), (6.0, 7.0, 5.5), (n * 4, 3))
    around = around[(np.abs(around[:, 0]) > 2.9) | (np.abs(around[:, 1]) > 3.4) | (around[:, 2] > 3.2)][:n]
    out = rng.uniform(size=n) < 0.35
    start = np.where(out[:, None], around, inside)
    gate, hole = _towards_hole(rng, frame, n)
    gate = np.where(out[:, None], 0.5 * (start + hole) + np.array([0.0, 0.0, 0.8]), gate)
    return dict(rush=rng.uniform(0.0, RUSH, rush), start=start, gate=gate, hole=hole, takes=rng.uniform(2.0, 3.6, n),
                size=np.where(out, rng.uniform(0.3, 0.6, n), rng.uniform(0.12, 0.28, n)),
                thick=np.concatenate([rng.uniform(0.35, 0.55, rush), rng.uniform(0.2, 0.4, table)]))


JETS = 0.02                                 # one more puff out of the hole so often, while the air streams out


def _jets(frame, seed=29, table=300):
    """The air as it leaves by the hole, seen from the room: white puffs, born in the hole one
    every JETS seconds, that are thrown out into the dark, slow, swell and are gone. Each is like
    one of the `table` that follow."""
    rng = np.random.default_rng(seed)
    _, hole = _towards_hole(rng, frame, table, spread=0.7)
    out = -frame["inward"]
    throw = out[None, :] * rng.uniform(2.0, 5.0, (table, 1)) + frame["across"][None, :] * rng.normal(0.0, 0.9, (table, 1)) \
        + frame["up"][None, :] * rng.normal(0.6, 0.8, (table, 1))
    return dict(start=hole, throw=throw, takes=rng.uniform(0.7, 1.4, table), size=rng.uniform(0.35, 0.7, table), grow=rng.uniform(1.2, 2.6, table),
                thick=rng.uniform(0.35, 0.65, table))


VENT = 0.035                                # one more streak of the last air up through the open iris so often: few, as they cost
VENT_FOR = 4.0                              # and for how long they are born: after that it is still


def _vents(seed=31, table=240):
    """The last of the air, going up and out through Airlock 00 once it is open: streaks born over
    the deck and round its edges, drawn in under the hatch, faster and faster, and up out of it.
    Each is like one of the `table` that follow, one born every VENT seconds."""
    rng = np.random.default_rng(seed)
    r = 1.8 * np.sqrt(rng.uniform(0.04, 1.0, table))
    a = rng.uniform(0.0, 2 * math.pi, table)
    start = np.c_[r * np.cos(a), r * np.sin(a), rng.uniform(DZ - 0.5, DZ + 1.4, table)]
    gate = np.c_[0.3 * r * np.cos(a), 0.3 * r * np.sin(a), np.full(table, HZ - 0.45)]
    out = np.c_[rng.normal(0.0, 0.25, (table, 2)), HZ + rng.uniform(1.2, 2.4, table)]
    return dict(start=start, gate=gate, out=out, takes=rng.uniform(0.8, 1.4, table), size=rng.uniform(0.06, 0.13, table),
                thick=rng.uniform(0.2, 0.4, table))


DUST_BOX = ((-2.4, -2.9, 0.1), (2.4, 2.9, 3.5))     # where the dust hangs: the room, up to under the deck's rail
MOTE = (0.002, 0.006)                               # how big a mote of it is, the smallest and the largest


def _gust(frame, seed=17, n=1600):
    """The room's dust, drawn out after the air: each mote starts where it hung (as `dust` has it
    at its own time 0, near enough), waits until the rush reaches it, and goes."""
    rng = np.random.default_rng(seed)
    start, size = fx.hang(n, 21, DUST_BOX[0], DUST_BOX[1], 0.0, speed=0.02, size=MOTE)
    gate, hole = _towards_hole(rng, frame, n)
    wait = 0.05 + 0.12 * np.linalg.norm(start - gate, axis=1) + rng.uniform(0.0, 0.25, n)
    return dict(start=start, size=size, gate=gate, hole=hole, wait=wait, takes=rng.uniform(1.2, 2.4, n), wobble=rng.uniform(0, 2 * math.pi, (n, 3)))


# Loose papers about the room: where each lies (its middle), and how it is turned on its face.
PAPERS = (((1.62, 2.62, 0.765), 12.0), ((2.02, 2.52, 0.767), -20.0), ((1.85, 2.78, 0.769), 40.0), ((0.25, 2.55, 0.808), 75.0),
          ((1.45, 1.85, 0.003), 30.0), ((2.0, -0.6, 0.003), -15.0), ((-1.25, 2.5, 0.61), 5.0), ((0.9, -2.0, 0.003), 62.0),
          ((-0.6, 0.6, 0.003), -40.0), ((2.25, 0.4, 0.003), 18.0))


def _papers(seed=23):
    """When each loose paper lifts, how long it takes to go, and how it tumbles."""
    rng = np.random.default_rng(seed)
    n = len(PAPERS)
    at = np.array([p for p, _ in PAPERS])
    gate = np.array([1.95, 2.55, 2.3]) + rng.uniform(-1, 1, (n, 3)) * np.array([0.5, 0.35, 0.45])
    axis = rng.normal(size=(n, 3))
    axis /= np.linalg.norm(axis, axis=1, keepdims=True)
    return dict(at=at, turn=np.radians([t for _, t in PAPERS]), gate=gate, wait=0.12 + 0.18 * np.linalg.norm(at - gate, axis=1) + rng.uniform(0, 0.3, n),
                takes=rng.uniform(1.6, 2.6, n), axis=axis, spin=rng.uniform(3.0, 9.0, n), lift=rng.uniform(0.3, 0.9, n))


def _mist(stage, name, glows=0.05):
    """The mist's material: each puff is a square that faces the camera, white and soft, clear
    at its edge (the numbers each corner carries, "mist_u" and "mist_v", say where in the square a
    point is), as thick as "mist_k" says. It is lit as a cloud is, so it catches the red, and
    `glows` a little of its own, so that it shows white against the dark (the jet outside the
    hole, which nothing lights, glows more)."""
    import bpy
    m = bpy.data.materials.get(name) or bpy.data.materials.new(name)
    tree = m.node_tree
    tree.nodes.clear()
    new, link = tree.nodes.new, tree.links.new
    out = new("ShaderNodeOutputMaterial")
    u, v, k = (new("ShaderNodeAttribute") for _ in range(3))
    u.attribute_name, v.attribute_name, k.attribute_name = "mist_u", "mist_v", "mist_k"
    both = new("ShaderNodeCombineXYZ")
    link(u.outputs["Fac"], both.inputs["X"])
    link(v.outputs["Fac"], both.inputs["Y"])
    far = new("ShaderNodeVectorMath")
    far.operation = "LENGTH"
    link(both.outputs["Vector"], far.inputs[0])
    wisps = new("ShaderNodeTexNoise")                       # not quite round: the edge is torn
    wisps.inputs["Scale"].default_value = 2.2
    wisps.inputs["Detail"].default_value = 3.0
    link(both.outputs["Vector"], wisps.inputs["Vector"])
    torn = new("ShaderNodeMath")
    torn.operation = "MULTIPLY_ADD"
    torn.inputs[1].default_value = 0.6
    link(wisps.outputs["Factor"], torn.inputs[0])
    link(far.outputs["Value"], torn.inputs[2])
    soft = new("ShaderNodeMapRange")
    soft.interpolation_type = "SMOOTHSTEP"
    soft.inputs["From Min"].default_value, soft.inputs["From Max"].default_value = 1.25, 0.35
    link(torn.outputs["Value"], soft.inputs["Value"])
    much = new("ShaderNodeMath")
    much.operation = "MULTIPLY"
    link(soft.outputs["Result"], much.inputs[0])
    link(k.outputs["Fac"], much.inputs[1])
    white = new("ShaderNodeBsdfDiffuse")
    white.inputs["Color"].default_value = (0.85, 0.88, 0.92, 1.0)
    glow = new("ShaderNodeEmission")
    glow.inputs["Color"].default_value = (0.75, 0.82, 0.95, 1.0)
    glow.inputs["Strength"].default_value = glows
    lit = new("ShaderNodeAddShader")
    link(white.outputs["BSDF"], lit.inputs[0])
    link(glow.outputs["Emission"], lit.inputs[1])
    clear = new("ShaderNodeBsdfTransparent")
    mix = new("ShaderNodeMixShader")
    link(much.outputs["Value"], mix.inputs["Factor"])
    link(clear.outputs["BSDF"], mix.inputs[1])
    link(lit.outputs["Shader"], mix.inputs[2])
    link(mix.outputs["Shader"], out.inputs["Surface"])
    return m


def _space(stage, name):
    """Space, as a material: black, and stars in it drawn as the stage's sky draws them (see
    Stage.sky), but fewer, larger and brighter: through the iris they are all there is to say
    that it opens on the sky, and they must still show on a phone."""
    import bpy
    m = bpy.data.materials.get(name) or bpy.data.materials.new(name)
    tree = m.node_tree
    tree.nodes.clear()
    new, link = tree.nodes.new, tree.links.new
    out = new("ShaderNodeOutputMaterial")
    where = new("ShaderNodeTexCoord")
    cells = new("ShaderNodeTexVoronoi")
    cells.feature = "F1"
    cells.inputs["Scale"].default_value = 55.0                      # a star to each 2 cm square or so
    near = new("ShaderNodeMath")
    near.operation = "LESS_THAN"
    near.inputs[1].default_value = 0.085
    parts = new("ShaderNodeSeparateColor")
    few = new("ShaderNodeMath")
    few.operation = "POWER"
    few.inputs[1].default_value = 6.0                               # most faint, a few bright
    both = new("ShaderNodeMath")
    both.operation = "MULTIPLY"
    bright = new("ShaderNodeMath")
    bright.operation = "MULTIPLY"
    bright.inputs[1].default_value = 4.0 * STARS
    shine = new("ShaderNodeEmission")
    shine.inputs["Color"].default_value = (1.0, 0.95, 0.9, 1.0)
    link(where.outputs["Object"], cells.inputs["Vector"])
    link(cells.outputs["Distance"], near.inputs[0])
    link(cells.outputs["Color"], parts.inputs["Color"])
    link(parts.outputs["Red"], few.inputs[0])
    link(near.outputs["Value"], both.inputs[0])
    link(few.outputs["Value"], both.inputs[1])
    link(both.outputs["Value"], bright.inputs[0])
    link(bright.outputs["Value"], shine.inputs["Strength"])
    link(shine.outputs["Emission"], out.inputs["Surface"])
    return m


def _glints(stage, name, hue):
    """Dust's material: it only ever adds light. Lit, a mote shines (more when the light is
    behind it, as dust in a beam does); in the dark it is not there. A plain material would show
    a mote in shadow as a black speck against a lit wall."""
    import bpy
    from kit.stage import colour
    m = bpy.data.materials.get(name) or bpy.data.materials.new(name)
    tree = m.node_tree
    tree.nodes.clear()
    new, link = tree.nodes.new, tree.links.new
    out = new("ShaderNodeOutputMaterial")
    clear = new("ShaderNodeBsdfTransparent")
    through = new("ShaderNodeBsdfTranslucent")
    through.inputs["Color"].default_value = colour(hue)
    face = new("ShaderNodeBsdfDiffuse")
    face.inputs["Color"].default_value = colour(hue)
    lit = new("ShaderNodeAddShader")
    link(through.outputs["BSDF"], lit.inputs[0])
    link(face.outputs["BSDF"], lit.inputs[1])
    both = new("ShaderNodeAddShader")
    link(clear.outputs["BSDF"], both.inputs[0])
    link(lit.outputs["Shader"], both.inputs[1])
    link(both.outputs["Shader"], out.inputs["Surface"])
    return m


def _clear_of_lens(stage, places, sizes, near=0.9, soft=1.2):
    """Motes right in front of the lens would be blots: those nearer than `near` are left out,
    and those a little further are made smaller."""
    eye = np.array(stage.eye.matrix_world.translation)
    far = np.linalg.norm(places - eye, axis=1)
    keep = far > near
    return places[keep], (sizes * np.clip((far - near) / soft, 0.0, 1.0))[keep]


def _nothing(stage, name):
    """An effect with nothing to show this frame: one triangle with no size, where no one looks."""
    stage.shape(name, np.zeros((3, 3)) + [0.0, 0.0, -60.0], np.array([[0, 1, 2]]))


def _spun(offsets, axis, angle):
    """Corners (n, k, 3) turned about their own middles: each of the n about its axis (n, 3) by
    its angle (n,), in radians."""
    c, s = np.cos(angle)[:, None, None], np.sin(angle)[:, None, None]
    a = axis[:, None, :]
    return offsets * c + np.cross(np.broadcast_to(a, offsets.shape), offsets) * s + a * np.sum(a * offsets, axis=2, keepdims=True) * (1 - c)


# ---------------------------------------------------------------- controls

def lantern(stage, k, swing=0.0):
    """The lantern outside the window: how brightly it burns (1 as it should, 0 out; a shot that
    makes `k` flutter makes it gutter), and how far it has swung on its chain, in degrees: plus
    swings it along the wall towards +x and a little out from it, minus the other way. It is the
    room's warm light, and that goes with it."""
    from mathutils import Matrix, Vector
    kept = stage.kept["set"]
    k = min(1.0, max(0.0, k))
    a = math.radians(20.0)
    sway = Vector((-math.sin(a), -math.cos(a), 0.0))                  # turning about this carries it towards +x and out
    turn = Matrix.Translation(Vector(HOOK)) @ Matrix.Rotation(math.radians(swing), 4, sway) @ Matrix.Translation(-Vector(HOOK))
    for thing, rest in kept["rest"]:
        thing.matrix_world = turn @ rest
    kept["lamp"].location = turn @ Vector(kept["flame_at"])
    # What comes in at the window swings the other way, across the room: softened, as a broad
    # light is (the true angle would throw it half as far again).
    moved = kept["lamp"].location - Vector(kept["flame_at"])
    _aim_at(kept["spill"], SPILL, (SPILL_LOOK[0] - 4.0 * moved.x, SPILL_LOOK[1], SPILL_LOOK[2] - 4.0 * moved.z))
    stage.glows(kept["flame"], FLAME_GLOWS * k)
    stage.glows(kept["glass"], GLASS_GLOWS * k)
    stage.lit(kept["lamp"], 45.0 * k)
    stage.lit(kept["spill"], 85.0 * k)
    stage.lit(kept["key"], KEY_GLOWS * k)


def alarm(stage, t, k=1.0):
    """The alarm: four red beacons round the hatch, each turning once a second, two of them
    throwing their beams over the room, the room red from above, and the red it throws back up
    at the crown, all throbbing with them; the hatch's own two lamps blink. `t` is how long they
    have been on (nothing before 0: they are dark), `k` how strongly (0 to 1). The dome's air
    goes red with them."""
    kept = stage.kept["set"]
    on = min(1.0, max(0.0, k)) if t >= 0 else 0.0
    turn = 2 * math.pi * max(0.0, t)
    eye = stage.eye.matrix_world.translation
    for i, glow in enumerate(kept["beacons"]):
        bx, by = BEACONS[i]
        facing = turn + i * math.pi / 2                              # which way its beam points now
        seen = math.atan2(eye.y - by, eye.x - bx)                    # it flashes as its beam sweeps past the camera
        flash = max(0.0, math.cos(facing - seen)) ** 6
        stage.glows(glow, on * (6.0 + 40.0 * flash))
    for n, i in enumerate((0, 2)):
        bx, by = BEACONS[i]
        facing = turn + i * math.pi / 2
        down = math.radians(BEAM_DOWN)
        way = np.array([math.cos(facing) * math.cos(down), math.sin(facing) * math.cos(down), -math.sin(down)])
        start = np.array([bx, by, HZ - 0.1])
        far = start[2] / -way[2]                                     # to the floor, or to a wall if it is nearer
        for j, edge in ((0, W / 2), (1, D / 2)):
            if abs(way[j]) > 1e-6:
                far = min(far, (math.copysign(edge, way[j]) - start[j]) / way[j])
        far = max(far, 0.5)
        end = start + way * far
        spot = kept["red"][n]
        _aim_at(spot, tuple(start), tuple(end))
        stage.lit(spot, ALARM_SPOT * on)
        beam = stage.shaft("LoftBeam%d" % i, at=tuple(start), look=tuple(end), wide=0.22 * far, hue=world.RED, strength=0.02 * on, narrow=0.1)
        stage.hide(beam, on <= 0.0)
    throb = 0.5 + 0.5 * math.cos(2 * turn)                          # two beams go round: the room throbs twice a turn
    # The red the room throws back comes down from round the hatch, over the deck: brighter there
    # and on whoever stands under it than on the walls, so the light is not flat.
    fill = kept["fill"]
    stage.lit(fill, fx.mix(18.0, RED_FILL[0] + RED_FILL[1] * throb, on), _hex(fx.mix(_rgb(FILL), _rgb(world.RED), on)))
    fill.data.size, fill.data.size_y = fx.mix(W, RED_SIZE, on), fx.mix(D, RED_SIZE, on)
    _aim_at(fill, fx.mix(FILL_AT, RED_AT, on), fx.mix(FILL_LOOK, RED_LOOK, on))
    stage.lit(kept["red_glow"], on * (20.0 + 20.0 * throb))
    stage.lit(kept["door"], DOOR_BLUE * (1.0 - 0.35 * on))                 # the dome's cold blue is still there, in the gaps: the red is in here
    stage.lit(kept["earth"], EARTH_BLUE * (1.0 - 0.2 * on))
    stage.glows(kept["lamps"], on * 14.0 * fx.pulse(max(0.0, t), every=0.5, on=0.5, soft=0.05))
    _air(stage, hue=_hex(fx.mix(_rgb(BLUE_AIR), _rgb(RED_AIR), 0.85 * on)))


def crack(stage, k):
    """Cracks spreading over the failing pane, white: 0 none, 1 all over it. They run out from
    where it gives, branch, and are joined by rings, as `k` grows."""
    kept = stage.kept["set"]
    frame = kept["frame"]
    k = min(1.0, max(0.0, k))
    corners, tris = [], []
    for p, q, born, wide in kept["lines"]:
        f = min(1.0, max(0.0, (k - born) / 0.08))
        if f <= 0:
            continue
        q = p + (q - p) * f
        way = (q - p) / max(1e-9, np.linalg.norm(q - p))
        side = np.array([-way[1], way[0]]) * wide / 2
        n = len(corners)
        corners += [p - side, q - side, q + side, p + side]
        tris += [(n, n + 1, n + 2), (n, n + 2, n + 3)]
    if not tris:
        _nothing(stage, "LoftCracks")
    else:
        flat = np.array(corners)
        at = frame["middle"] + frame["inward"] * (frame["inner"] + 0.015) + flat[:, :1] * frame["across"] + flat[:, 1:] * frame["up"]
        stage.shape("LoftCracks", at, np.array(tris))
    # And the glass between them clouds over, a little: it is a pane, not the sky, that is breaking.
    if k <= 0:
        _nothing(stage, "LoftFrost")
        return
    outline = frame["outline"]
    at = frame["middle"] + frame["inward"] * (frame["inner"] + 0.01) + outline[:, :1] * frame["across"] + outline[:, 1:] * frame["up"]
    stage.shape("LoftFrost", at, np.array([(0, i, i + 1) for i in range(1, len(outline) - 1)]))
    frost = kept["frost"].node_tree.nodes["Principled BSDF"]
    frost.inputs["Alpha"].default_value = 0.1 * k
    frost.inputs["Emission Strength"].default_value = 0.1 * k


def burst(stage, t):
    """The failing pane bursting outwards, `t` seconds after it goes: before 0 it is there (and
    `crack` says how it looks); from 0 it is gone, its pieces fly out into the dark and are gone
    in three seconds, and the air streams out after them, for as long as this is called: white
    mist that rushes through the broken corner and out at the hole, the room's dust, the loose
    papers, and the drawings lift on their pins. The air thins, so the sky beyond goes black."""
    kept = stage.kept["set"]
    gone = t >= 0
    stage.hide(kept["pane"], gone)
    stage.hide(stage.thing("LoftCracks"), gone)
    stage.hide(stage.thing("LoftFrost"), gone)
    stage.hide(stage.thing("LoftDust"), gone)
    _air(stage, thick=THICK * (0.25 + 0.75 * math.exp(-max(0.0, t) / 2.5)))
    _shatter(stage, t)
    _stream(stage, t)
    _jet(stage, t)
    _sweep(stage, t)
    _lift(stage, t)


def _shatter(stage, t):
    """The pane's pieces, flying."""
    kept = stage.kept["set"]
    s = kept["shards"]
    alive = (t >= 0) & (t < s["life"])
    if not alive.any():
        _nothing(stage, "LoftShards")
        return
    a = max(0.0, t)
    shrink = np.clip((s["life"] - a) / 0.6, 0.0, 1.0)[alive]
    middle = s["middle"][alive] + s["throw"][alive] * a + np.array([0.0, 0.0, -0.5 * fx.MOON * a * a])
    corners = middle[:, None, :] + _spun(s["offset"][alive], s["axis"][alive], s["spin"][alive] * a) * shrink[:, None, None]
    m = len(middle)
    stage.shape("LoftShards", corners.reshape(-1, 3), np.arange(m * 3).reshape(-1, 3))


def _stream(stage, t):
    """The mist: soft squares facing the camera, each drawn along its way out. It thins as the
    air runs out."""
    kept = stage.kept["set"]
    p = kept["puffs"]
    rush = len(p["rush"])
    table = len(p["takes"]) - rush
    if t < 0:
        _nothing(stage, "LoftMist")
        return
    first = max(0, int(math.floor((t - RUSH - p["takes"].max()) / PUFFS)))
    last = int(math.floor((t - RUSH) / PUFFS))
    steady = np.arange(first, last + 1) if last >= 0 else np.zeros(0, int)
    which = np.concatenate([np.arange(rush), rush + steady % table])
    age = t - np.concatenate([p["rush"], RUSH + PUFFS * steady])
    takes = p["takes"][which]
    alive = (age >= 0) & (age < takes)
    if not alive.any():
        _nothing(stage, "LoftMist")
        return
    which, age, takes = which[alive], age[alive], takes[alive]
    u = (age / takes) ** 1.8                                         # slow to start, then faster and faster
    at = _bezier(p["start"][which], p["gate"][which], p["hole"][which], u)
    size = p["size"][which] * (0.8 + 1.1 * u)
    thick = p["thick"][which] * np.clip(age / 0.25, 0.0, 1.0) * np.clip((1.0 - u) / 0.35, 0.0, 1.0) * (0.35 + 0.65 * math.exp(-t / 6.0))
    way = 2 * (1 - u)[:, None] * (p["gate"][which] - p["start"][which]) + 2 * u[:, None] * (p["hole"][which] - p["gate"][which])
    _streaks(stage, "LoftMist", at, size, way, 1.7 + 2.2 * u, thick)      # streaks, longer as they go faster


def _jet(stage, t):
    """The air as it leaves by the hole: a white plume thrown out into the dark, as long as the
    air streams out, and thinning as it runs out. Seen from the room, it is what says, far off
    behind Pao, that the air is going."""
    kept = stage.kept["set"]
    j = kept["jets"]
    table = len(j["takes"])
    if t < 0:
        _nothing(stage, "LoftJet")
        return
    first = max(0, int(math.floor((t - j["takes"].max()) / JETS)))
    born = np.arange(first, int(math.floor(t / JETS)) + 1)
    which, age = born % table, t - JETS * born
    alive = (age >= 0) & (age < j["takes"][which])
    which, age = which[alive], age[alive]
    if not len(which):
        _nothing(stage, "LoftJet")
        return
    u = age / j["takes"][which]
    gone = (1.0 - np.exp(-2.5 * age)) / 2.5                              # thrown hard, and slowed as it spreads
    at = j["start"][which] + j["throw"][which] * gone[:, None]
    size = j["size"][which] * (1.0 + j["grow"][which] * u)
    thick = j["thick"][which] * np.clip(age / 0.08, 0.0, 1.0) * (1.0 - u) ** 1.5 * (0.15 + 0.85 * math.exp(-t / 3.0))
    _streaks(stage, "LoftJet", at, size, j["throw"][which], 1.0 + 0.8 * (1.0 - u), thick)


def _streaks(stage, name, at, size, way, long_, thick):
    """Puffs of mist as soft squares that face the camera, each drawn out `long_` times along the
    way it goes (`way`, (n, 3)), as the camera sees it, and as thick as `thick` says; none right in
    front of the lens."""
    eye = stage.eye.matrix_world
    right = np.array(eye.col[0][:3])
    up = np.array(eye.col[1][:3])
    flat = np.stack([way @ right, way @ up], axis=1)                 # which way it goes, as the camera sees it
    flat /= np.maximum(np.linalg.norm(flat, axis=1, keepdims=True), 1e-6)
    along = flat[:, :1] * right + flat[:, 1:] * up
    across = -flat[:, 1:] * right + flat[:, :1] * up
    long_ = np.broadcast_to(np.asarray(long_, float), (len(at),))
    corner = np.array([[-1, -1], [1, -1], [1, 1], [-1, 1]], float)
    places = at[:, None, :] + size[:, None, None] * (corner[None, :, :1] * along[:, None, :] * long_[:, None, None] + corner[None, :, 1:] * across[:, None, :])
    near = np.linalg.norm(at - np.array(eye.translation), axis=1)
    thick = thick * np.clip((near - 0.5) / 1.0, 0.0, 1.0)
    n = len(at)
    tris = (np.arange(n)[:, None, None] * 4 + np.array([[0, 1, 2], [0, 2, 3]])[None]).reshape(-1, 3)
    stage.shape(name, places.reshape(-1, 3), tris, more={"mist_u": np.tile(corner[:, 0], n), "mist_v": np.tile(corner[:, 1], n), "mist_k": np.repeat(thick, 4)})


def _sweep(stage, t):
    """The room's dust, drawn out after the air."""
    kept = stage.kept["set"]
    g = kept["gust"]
    go = t - g["wait"]
    u = np.clip(go / g["takes"], 0.0, 1.0) ** 1.5
    alive = (t >= 0) & (u < 1.0)
    if not alive.any():
        _nothing(stage, "LoftGust")
        return
    shake = 0.05 * np.sin(g["wobble"][alive] + 9.0 * max(0.0, t)) * (u[alive] > 0)[:, None]
    at = _bezier(g["start"][alive], g["gate"][alive], g["hole"][alive], u[alive]) + shake
    at, size = _clear_of_lens(stage, at, g["size"][alive] * (1.0 + 0.6 * u[alive]))
    if not len(at):
        _nothing(stage, "LoftGust")
        return
    stage.motes("LoftGust", at, size, material=kept["dust"])


def _lift(stage, t):
    """The loose papers, and the drawings on their pins."""
    from mathutils import Matrix
    kept = stage.kept["set"]
    p = kept["papers"]
    n = len(p["at"])
    half = np.array([[-0.105, -0.1485, 0.0], [0.105, -0.1485, 0.0], [0.105, 0.1485, 0.0], [-0.105, 0.1485, 0.0]])
    c, s = np.cos(p["turn"]), np.sin(p["turn"])
    flat = np.stack([half[None, :, 0] * c[:, None] - half[None, :, 1] * s[:, None], half[None, :, 0] * s[:, None] + half[None, :, 1] * c[:, None],
                     np.zeros((n, 4))], axis=2)
    go = np.clip(t - p["wait"], 0.0, None) if t >= 0 else np.zeros(n)
    u = np.clip(go / p["takes"], 0.0, 1.0)
    there = u < 1.0
    rise = p["at"] + np.array([0.0, 0.0, 1.0]) * p["lift"][:, None]
    at = (1 - u[:, None]) ** 3 * p["at"] + 3 * (1 - u[:, None]) ** 2 * u[:, None] * rise + 3 * (1 - u[:, None]) * u[:, None] ** 2 * p["gate"] + u[:, None] ** 3 * kept["frame"]["middle"]
    corners = at[:, None, :] + _spun(flat, p["axis"], p["spin"] * go)
    if not there.any():
        _nothing(stage, "LoftPapers")
    else:
        k = np.arange(there.sum())
        stage.shape("LoftPapers", corners[there].reshape(-1, 3), (k[:, None, None] * 4 + np.array([[0, 1, 2], [0, 2, 3]])[None]).reshape(-1, 3))
    for i, (thing, top) in enumerate(kept["drawings"]):
        a = 0.0
        if t >= 0:
            a = math.radians(10.0 + 9.0 * (i % 3)) * (1.0 - math.exp(-4.0 * t)) * (0.7 + 0.3 * math.sin(2 * math.pi * (2.1 + 0.37 * i) * t + i))
        thing.matrix_world = Matrix(top.tolist()) @ Matrix.Rotation(-a, 4, "X")


def iris(stage, open_):
    """Airlock 00's iris: 0 shut, 1 open (its eight blades turned back out of the way). Beyond it
    is the sky."""
    from mathutils import Quaternion
    k = min(1.0, max(0.0, open_))
    a = math.radians(16.3 - 76.3 * k)                                 # each blade turns about its own pin
    for blade, rest in stage.kept["set"]["blades"]:
        blade.rotation_quaternion = rest @ Quaternion((0.0, 0.0, 1.0), a)


def vent(stage, t):
    """The last of the room's air rushing up and out through Airlock 00, `t` seconds after its
    iris opens (a shot opens it with `iris` too): white mist drawn up off the deck and round it,
    in under the hatch and out at the top, fast, thinning to nothing in three seconds or so,
    when all is still. Before 0, nothing. It glows a little, as the jet out of the pane does, so
    that it shows white against the red and the black of the sky."""
    v = stage.kept["set"]["vents"]
    table = len(v["takes"])
    if t < 0 or t > VENT_FOR + v["takes"].max():
        _nothing(stage, "LoftVent")
        return
    first = max(0, int(math.floor((t - v["takes"].max()) / VENT)))
    born = np.arange(first, int(math.floor(min(t, VENT_FOR) / VENT)) + 1)
    which, age = born % table, t - VENT * born
    alive = (age >= 0) & (age < v["takes"][which])
    which, age = which[alive], age[alive]
    if not len(which):
        _nothing(stage, "LoftVent")
        return
    u = (age / v["takes"][which]) ** 1.6                              # slow to start, then faster and faster
    at = _bezier(v["start"][which], v["gate"][which], v["out"][which], u)
    way = 2 * (1 - u)[:, None] * (v["gate"][which] - v["start"][which]) + 2 * u[:, None] * (v["out"][which] - v["gate"][which])
    thick = v["thick"][which] * np.clip(age / 0.15, 0.0, 1.0) * np.clip((1.0 - u) / 0.3, 0.0, 1.0) * math.exp(-t / 1.3)
    _streaks(stage, "LoftVent", at, v["size"][which] * (0.8 + 0.8 * u), way, 3.0 + 4.0 * u, thick)      # streaks, longer as they go faster


def locker(stage, open_):
    """The locker's door: 0 shut, 1 open (90 degrees, swung towards the hatch)."""
    from mathutils import Quaternion
    kept = stage.kept["set"]
    kept["leaf"].rotation_quaternion = kept["leaf_rest"] @ Quaternion((0.0, 0.0, 1.0), math.radians(90.0 * min(1.0, max(0.0, open_))))


def helmet(stage, there):
    """The helmet on the locker's shelf and its pack under it (True), or gone from the locker
    (False: out of the picture, until props.wear puts them on Pao)."""
    from mathutils import Matrix
    kept = stage.kept["set"]
    helm = kept["helmet"]
    for key in ("helmet", "pack"):
        stage.hide(helm[key], not there)
    stage.hide(helm["hose"], True)
    if there:
        helm["helmet"].matrix_world = Matrix.Translation(PLACES["helmet_at"])
        helm["pack"].matrix_world = Matrix.Translation((LOCKER[0] + 0.05, LOCKER[1] - 0.08, DZ + 0.06 + 0.215)) @ Matrix.Rotation(math.pi, 4, "Z") \
            @ Matrix.Translation(tuple(-v for v in props.PACK))


def capsule(stage, there):
    """The seed in its capsule, standing on its table under the drawing of it, glowing faintly
    (True); or gone from it (False: out of the picture, until props.carry puts it in his paws)."""
    from mathutils import Matrix
    kept = stage.kept["set"]
    seed = kept["capsule"]
    stage.hide(seed["capsule"], not there)
    if there:
        seed["capsule"].matrix_world = Matrix.Translation(STAND) @ Matrix.Rotation(math.pi, 4, "Z")
        props.glow(stage, seed, 1.5)


def dust(stage, t):
    """Dust hanging in the air of the room, wandering slowly: it shows where the light falls.
    Once the pane bursts (see `burst`) it is drawn out with the air, and this shows nothing."""
    places, sizes = fx.hang(1600, 21, DUST_BOX[0], DUST_BOX[1], t, speed=0.02, size=MOTE)
    stage.motes("LoftDust", *_clear_of_lens(stage, places, sizes), material=stage.kept["set"]["dust"])


# ---------------------------------------------------------------- views

def _state(stage, lantern_=1.0, swing=0.0, alarm_=-1.0, crack_=0.0, burst_=-1.0, iris_=0.0, locker_=0.0, helmet_=True, capsule_=True, vent_=-1.0):
    """Everything the controls set, at once: the views of a tour share one stage, so each sets
    all of it."""
    lantern(stage, lantern_, swing)
    alarm(stage, alarm_)
    crack(stage, crack_)
    burst(stage, burst_)
    iris(stage, iris_)
    vent(stage, vent_)
    locker(stage, locker_)
    helmet(stage, helmet_)
    capsule(stage, capsule_)
    dust(stage, stage.t)


def _held(stage, how, **state):
    """Everything the controls set, as _state sets it, and the capsule in Pao's paws, held as
    props.ARMS[how] has them (his pose must have those arms)."""
    _state(stage, capsule_=False, **state)
    seed = stage.kept["set"]["capsule"]
    props.carry(stage, seed, how)
    props.glow(stage, seed, 1.5)


def _pao(place, t=0.0, look=None, face=None, k=1.0, **more):
    """Pao stood at one of the PLACES, alive, looking at a place, with a look on his face."""
    pose = dict(moves.alive(t), **dict(PLACES[place], **more))
    if look is not None:
        pose = moves.look_at(pose, look)
    if face is not None:
        pose = moves.face(pose, face, k)
    return pose


VIEWS = {
    # He comes in from the dome's cold blue, into the lantern's gold: seen from inside, under the deck.
    "enter": dict(at=(-0.4, 0.5, 1.0), look=(1.1, -3.0, 0.82), lens=26, pao=_pao("door", look=(0.6, 0.0, 1.4), face="wonder", k=0.7),
                  do=lambda stage, t: _state(stage)),
    # The whole room, over his shoulder as he takes it in: the deck, the cot, the bench, the desk, the drawings.
    "room": dict(at=(-0.9, -2.75, 1.85), look=(0.8, 1.6, 0.85), lens=20, pao=_pao("middle", at=(-0.75, -0.6, 0.0), heading=155.0, look=(1.6, 2.6, 1.0), face="awe", k=0.6),
                 do=lambda stage, t: _state(stage)),
    # Pao before the drawings, his face and theirs: he looks at the Earth.
    "wall": dict(at=(1.45, -2.4, 0.95), look=(1.9, 0.3, 1.0), lens=28, pao=_pao("wall", at=(1.75, 0.35, 0.0), heading=30.0, look=(2.5, -0.98, 1.1), face="wonder", k=0.7),
                 do=lambda stage, t: _state(stage)),
    # The six drawings, straight on.
    "drawings": dict(at=(0.1, 0.1, 1.15), look=(2.5, 0.1, 1.15), lens=19,
                     do=lambda stage, t: _state(stage)),
    # The seed on its table, under the drawings, and Pao bending to it from behind, in its light.
    "capsule": dict(at=(0.15, -0.7, 1.05), look=(1.8, 1.3, 0.8), lens=28, pao=_pao("capsule", look=(1.55, 1.2, 0.62), face="wonder", k=0.7),
                    do=lambda stage, t: _state(stage)),
    # Closer: Pao hugging the seed, his face in the gold from above, and over his shoulder, small,
    # the failing pane cracking through the broken corner.
    "hug": dict(at=(0.0, 0.45, 0.68), look=(1.9, 1.45, 0.95), lens=32,
                pao=_pao("capsule", heading=-60.0, look=(0.0, 0.45, 0.75), face="tender", k=0.8, **props.ARMS["chest"]),
                do=lambda stage, t: _held(stage, "chest", crack_=0.85)),
    # The pane, cracked all over, through the broken corner: as Pao sees it from the room.
    "crack": dict(at=(0.2, -0.5, 1.5), look=(8.0, 8.0, 4.0), lens=40,
                  do=lambda stage, t: _state(stage, crack_=1.0)),
    # A second after it bursts: the room red, the air streaming past to the broken corner, Pao turned to it,
    # the lantern swinging in the window behind him.
    "red": dict(at=(2.15, 0.6, 1.5), look=(0.3, -1.5, 1.0), lens=24, t=1.0, pao=_pao("middle", at=(0.6, -0.7, 0.0), heading=140.0, look=PANE, face="scared"),
                do=lambda stage, t: _state(stage, lantern_=0.3, swing=-22.0, alarm_=t + 1.2, crack_=1.0, burst_=t)),
    # Up on the deck, the locker shut: its stripes, its helmet and "EVA". Pao at the top of the steps.
    "locker": dict(at=(1.3, -1.6, 3.5), look=(-0.35, 1.0, 3.1), lens=20, t=3.0, pao=_pao("ramp_top", heading=100.0, look=(0.6, 1.0, 3.3), face="resolve", k=0.6),
                   do=lambda stage, t: _state(stage, lantern_=0.25, swing=-12.0, alarm_=t, crack_=1.0, burst_=t - 1.5)),
    # The locker open, the helmet in it, over his shoulder.
    "helmet": dict(at=(-1.25, -1.15, 3.5), look=(0.5, 1.3, 3.2), lens=26, t=3.5, pao=_pao("locker", at=(-0.7, 0.5, DZ), heading=140.0, look=PLACES["helmet_at"]),
                   do=lambda stage, t: _state(stage, lantern_=0.25, swing=8.0, alarm_=t, crack_=1.0, burst_=t - 2.0, locker_=1.0)),
    # From over the deck's edge, looking up at Airlock 00 half open: its name round it, its red lamps,
    # and the stars beyond.
    "hatch": dict(at=(0.1, -0.85, 2.62), look=(0.05, -0.25, 4.6), lens=13, t=4.1,
                  do=lambda stage, t: _state(stage, lantern_=0.2, alarm_=t, crack_=1.0, burst_=t - 2.5, iris_=0.5, locker_=1.0, helmet_=False)),
    # Low on the deck, from its back corner: Pao on the yellow ring with the seed in one paw, the
    # locker open beside him (its drawing on its side), and over him the iris winding open, the
    # last of the air going up through it. At this time a turning beam is on his face; between
    # beams he is lit from behind, by the room's red.
    "airlock": dict(at=(-1.25, 1.6, DZ + 0.25), look=(0.25, -0.2, DZ + 1.15), lens=17, t=6.667,
                    pao=_pao("deck", at=(-0.05, 0.1, DZ), heading=-140.0, look=(-1.25, 1.6, DZ + 1.1), face="resolve", **props.ARMS["paw_l"]),
                    do=lambda stage, t: _held(stage, "paw_l", lantern_=0.2, alarm_=t, crack_=1.0, burst_=t - 4.0, iris_=0.65, locker_=1.0, vent_=0.6)),
    # Pao on the deck, under the hatch, ready to jump, the beams going round him.
    "deck": dict(at=(1.55, -2.2, 3.0), look=(0.0, 0.1, 3.7), lens=22, t=5.65, pao=_pao("deck", heading=30.0, look=(0.45, -0.8, 3.85), face="resolve"),
                 do=lambda stage, t: _state(stage, lantern_=0.2, alarm_=t, crack_=1.0, burst_=t - 3.5, iris_=0.3, locker_=1.0, helmet_=False)),
}
