"""The vault: the cryo bunker under the dome's valley, where Pao has slept for 5,000 years. The
film opens here.

A concrete and steel room, 16 x 12 x 4.5 m (vault.forma): its floor is z = 0, its middle is the
origin, and the camera's side is -y. Seven pods stand in it (props/cryopod.forma): Pao's at the
head of the aisle by the near wall, the only one alight, and six dead ones in two columns either
side of the aisle, iced over, two of them open and empty. At the far end (+y) a rusted ramp goes
up to the blast door (props/door.forma, turned to face the room), and beyond the door there is
only light.

    power(stage, k)                 the pod's strips, its readout and their light: 1 working, 0 dead
    readout(stage, big, small="")   what the pod's screen says
    frost(stage, k)                 frost on the inside of Pao's lid: 1 frozen white, 0 clear
    lid(stage, open_)               Pao's lid: 0 shut, 1 fully open
    vapour(stage, t)                the cold breath that spills out, t seconds after the lid starts to open
    door(stage, open_)              the blast door: 0 shut (the room is dark), 1 wide open, and the light through it
    dust(stage, t)                  dust hanging in the air, wandering
    lamp(stage, k)                  the amber emergency lamp: 1 as it is, 0 out

A shot calls them from its tick, every frame. Each sets what it changes from its arguments alone.
"""
import math

import numpy as np

from kit import acting, fx, sets
from kit.panda import mf

from .. import world

HX, HY, HZ = 8.0, 6.0, 4.5                 # half as wide, half as deep, and how high the room is (as in vault.forma)
SILL, LAND, RUN = 1.0, 1.0, 3.2            # the doorway's sill, and the ramp up to it: its landing and its slope
PX = 3.4                                    # the columns of dead pods, either side of the aisle

# Pao's pod, and the measurements of the pod that a shot needs (as in cryopod.forma).
POD = (0.0, -3.0)                           # its middle, on the floor
BED = 0.40                                  # the top of its mattress
HINGE = (0.0, 1.07, 0.70)                   # its lid's hinge, from the pod's middle
OPEN = 82.0                                 # how far the lid turns up when it is fully open, in degrees
SCREEN = (1.19, 0.40, 1.04)                 # the middle of the readout's screen, from the pod's middle
TILT, TURN = -12.0, 20.0                    # the screen is tipped back this much, and turned this much to our right

# The dead pods: where each stands, how it is turned, and how far its lid is open (0 shut).
DEAD = [((-PX, -3.0), 1.5, 0.0), ((PX, -3.0), -1.0, 0.0), ((-PX, 0.0), 0.5, 74.0),
        ((PX, 0.0), 2.0, 0.0), ((-PX, 3.0), -1.5, 0.0), ((PX, 3.0), 1.0, 66.0)]

DOOR_AT = (0.0, HY + 1.0, 0.0)              # where door.forma's own middle goes: its wall's face is then the outside of ours
DOOR_OPEN = 105.0                           # how far the door swings when it is wide open, in degrees
SUN = (-0.32, 1.0, 0.62)                    # the way the light comes in through the door from: outside, up, a little from our left
SUNLIGHT = "#efe3cc"                        # world.SUNLIGHT, greyed: the light of the valley, through the haze of the dome

# Where things are, and where Pao goes. Each is dict(at=(x, y, z), heading=degrees); a heading of 0
# faces the camera's side (-y), 180 faces the door.
PLACES = {
    "pod": dict(at=(POD[0], POD[1] - 0.07, BED), heading=0.0),            # lying in his pod, on his back, head towards the door: dict(tip=-90, pivot=120, ...)
    "sit": dict(at=(POD[0], POD[1] + 0.1, BED), heading=0.0),             # sat up in his pod, facing the foot of it: acting.clip("sit")
    "floor": dict(at=(POD[0] - 1.2, POD[1] + 0.3, 0.0), heading=180.0),   # stood on the floor at the left of his pod, turned to the door
    "aisle": dict(at=(0.0, 0.0, 0.0), heading=180.0),                      # half way up the aisle between the dead pods
    "ramp_foot": dict(at=(0.0, HY - LAND - RUN - 0.45, 0.0), heading=180.0),   # at the foot of the ramp, facing up it
    "landing": dict(at=(0.0, HY - 0.5, SILL), heading=180.0),             # at the top of the ramp, before the door
    "door": dict(at=(0.0, HY + 0.6, SILL), heading=180.0),                # on the sill, in the doorway, close enough to push the door
    "readout": dict(at=(POD[0] + SCREEN[0], POD[1] + SCREEN[1], SCREEN[2]), heading=-TURN),   # the middle of the pod's screen, and the way it faces
    "lamp": dict(at=(2.55, HY - 0.13, 3.25), heading=0.0),                # the amber emergency lamp, on the far wall
    "roots": dict(at=(-6.8, 4.6, HZ), heading=0.0),                       # where the dead roots broke through the ceiling
}


def _lying(**more):
    """Pao asleep on his back in his pod."""
    return dict(tip=-90.0, pivot=120.0, eyes=mf.lids(1.0, 0.0), **dict(PLACES["pod"], **more))


def _local(point, pod=POD):
    """A place given from the pod's middle, in the room."""
    return (pod[0] + point[0], pod[1] + point[1], point[2])


def _screen(x, z, ahead=0.027):
    """A place on the face of the pod's screen, in the pod's own measurements: x across it, z up
    it, from its middle, and `ahead` in front of it."""
    a, b = math.radians(TILT), math.radians(TURN)
    y, z = -ahead * math.cos(a) - z * math.sin(a), -ahead * math.sin(a) + z * math.cos(a)
    return (x * math.cos(b) - y * math.sin(b) + SCREEN[0], x * math.sin(b) + y * math.cos(b) + SCREEN[1], z + SCREEN[2])


def _unseen(light, glints=True):
    """A light that lights the set, but is not itself seen by the camera (nor, unless it
    `glints`, in the glass)."""
    light.visible_camera = False
    light.visible_glossy = glints
    light.visible_transmission = False
    return light


def _rime(stage, name, face):
    """Frost for the inside of a lid: white and rough where it has grown, and nothing where it
    has not. It grows from the edge of the lid inwards, last over the sleeper's face (`face`, a
    place in the lid's own measurements), with a ragged edge: see `frost`. The kit has no such
    material, so it is made here from Blender's nodes."""
    import bpy
    m = bpy.data.materials.get(name) or bpy.data.materials.new(name)
    tree = m.node_tree
    tree.nodes.clear()
    new, link = tree.nodes.new, tree.links.new
    out = new("ShaderNodeOutputMaterial")
    where = new("ShaderNodeTexCoord")
    patches = new("ShaderNodeTexNoise")
    patches.inputs["Scale"].default_value = 6.0
    patches.inputs["Detail"].default_value = 8.0
    patches.inputs["Roughness"].default_value = 0.65
    far = new("ShaderNodeVectorMath")
    far.operation = "DISTANCE"
    far.inputs[1].default_value = face
    grown = new("ShaderNodeMath")                   # how soon the frost would go from here: late far from the face, and in the noise's high places
    grown.operation = "MULTIPLY_ADD"
    grown.inputs[1].default_value = 0.7
    spread = new("ShaderNodeMath")
    spread.operation = "MULTIPLY"
    spread.inputs[1].default_value = 0.9
    edge = new("ShaderNodeMapRange")
    edge.name = "Grown"                             # `frost` moves its edge
    thin = new("ShaderNodeTexNoise")                # and it is thinner in places, where what is inside shows through
    thin.inputs["Scale"].default_value = 2.5
    thin.inputs["Detail"].default_value = 3.0
    thick = new("ShaderNodeMapRange")
    thick.inputs["From Min"].default_value, thick.inputs["From Max"].default_value = 0.35, 0.65
    thick.inputs["To Min"].default_value, thick.inputs["To Max"].default_value = 0.72, 0.97
    cover = new("ShaderNodeMath")
    cover.operation = "MULTIPLY"
    grain = new("ShaderNodeTexNoise")               # crystals, that catch the light
    grain.inputs["Scale"].default_value = 160.0
    grain.inputs["Detail"].default_value = 2.0
    bump = new("ShaderNodeBump")
    bump.inputs["Strength"].default_value = 0.35
    white = new("ShaderNodeBsdfPrincipled")
    white.inputs["Base Color"].default_value = (0.74, 0.86, 0.95, 1.0)
    white.inputs["Roughness"].default_value = 0.42
    white.inputs["Sheen Weight"].default_value = 0.3
    through = new("ShaderNodeBsdfTranslucent")      # frost lets light through it: lit from inside, the lid glows
    through.inputs["Color"].default_value = (0.55, 0.78, 0.92, 1.0)
    both = new("ShaderNodeMixShader")
    both.inputs["Factor"].default_value = 0.45
    clear = new("ShaderNodeBsdfTransparent")
    mix = new("ShaderNodeMixShader")
    link(where.outputs["Object"], patches.inputs["Vector"])
    link(where.outputs["Object"], far.inputs[0])
    link(where.outputs["Object"], thin.inputs["Vector"])
    link(where.outputs["Object"], grain.inputs["Vector"])
    link(far.outputs["Value"], spread.inputs[0])
    link(patches.outputs["Fac"], grown.inputs[0])
    link(spread.outputs["Value"], grown.inputs[2])
    link(grown.outputs["Value"], edge.inputs["Value"])
    link(thin.outputs["Fac"], thick.inputs["Value"])
    link(edge.outputs["Result"], cover.inputs[0])
    link(thick.outputs["Result"], cover.inputs[1])
    link(grain.outputs["Fac"], bump.inputs["Height"])
    link(bump.outputs["Normal"], white.inputs["Normal"])
    link(white.outputs["BSDF"], both.inputs[1])
    link(through.outputs["BSDF"], both.inputs[2])
    link(cover.outputs["Value"], mix.inputs["Factor"])
    link(clear.outputs["BSDF"], mix.inputs[1])
    link(both.outputs["Shader"], mix.inputs[2])
    link(mix.outputs["Shader"], out.inputs["Surface"])
    _grow(m, 1.0)
    return m


def _hoar(stage, name, wide=1.55, long_=2.0):
    """Frost on the floor round a pod: thickest under it, thinning outwards to a ragged edge that
    fades into the concrete, about `wide` and `long_` from the pod's middle. Made from Blender's
    nodes, as `_rime` is."""
    import bpy
    m = bpy.data.materials.get(name) or bpy.data.materials.new(name)
    tree = m.node_tree
    tree.nodes.clear()
    new, link = tree.nodes.new, tree.links.new
    out = new("ShaderNodeOutputMaterial")
    where = new("ShaderNodeTexCoord")
    squash = new("ShaderNodeVectorMath")
    squash.operation = "MULTIPLY"
    squash.inputs[1].default_value = (1.0 / wide, 1.0 / long_, 0.0)
    far = new("ShaderNodeVectorMath")
    far.operation = "LENGTH"
    patches = new("ShaderNodeTexNoise")
    patches.inputs["Scale"].default_value = 2.2
    patches.inputs["Detail"].default_value = 9.0
    patches.inputs["Roughness"].default_value = 0.7
    ragged = new("ShaderNodeMath")
    ragged.operation = "MULTIPLY_ADD"
    ragged.inputs[1].default_value = 0.8
    edge = new("ShaderNodeMapRange")
    edge.inputs["From Min"].default_value, edge.inputs["From Max"].default_value = 1.45, 1.0
    grain = new("ShaderNodeTexNoise")
    grain.inputs["Scale"].default_value = 90.0
    grain.inputs["Detail"].default_value = 2.0
    bump = new("ShaderNodeBump")
    bump.inputs["Strength"].default_value = 0.5
    white = new("ShaderNodeBsdfPrincipled")
    white.inputs["Base Color"].default_value = (0.70, 0.82, 0.92, 1.0)
    white.inputs["Roughness"].default_value = 0.35
    clear = new("ShaderNodeBsdfTransparent")
    mix = new("ShaderNodeMixShader")
    link(where.outputs["Object"], squash.inputs[0])
    link(squash.outputs["Vector"], far.inputs[0])
    link(where.outputs["Object"], patches.inputs["Vector"])
    link(where.outputs["Object"], grain.inputs["Vector"])
    link(patches.outputs["Fac"], ragged.inputs[0])
    link(far.outputs["Value"], ragged.inputs[2])
    link(ragged.outputs["Value"], edge.inputs["Value"])
    link(grain.outputs["Fac"], bump.inputs["Height"])
    link(bump.outputs["Normal"], white.inputs["Normal"])
    link(edge.outputs["Result"], mix.inputs["Factor"])
    link(clear.outputs["BSDF"], mix.inputs[1])
    link(white.outputs["BSDF"], mix.inputs[2])
    link(mix.outputs["Shader"], out.inputs["Surface"])
    return m


def _grow(material, k):
    """How much of a lid a frost material covers: 1 all of it, 0 none."""
    edge = material.node_tree.nodes["Grown"]
    at = (1.0 - k) * 2.6 - 0.05
    edge.inputs["From Min"].default_value, edge.inputs["From Max"].default_value = at - 0.05, at + 0.05


def _by_name(brought):
    """What bring gave, by the names the parts have in the .forma file (a second copy of a file
    comes with its names ending .001)."""
    return {name.split(".")[0]: part for name, part in brought.items()}


def _twin(stage, pod, at, turn):
    """One more pod like `pod` (by name, as `_by_name` gives it), sharing its meshes and its
    materials: it costs little."""
    root = stage.copy(pod[""], at=at, turn=turn)
    out = {"": root}
    for name, part in pod.items():
        if name and part.parent is pod[""]:
            twin = stage.copy(part)
            twin.parent = root
            out[name] = twin
    return out


def build(stage):
    import bpy
    room = stage.bring(sets.made("pao/sets/vault.forma"), name="vault")
    pod = _by_name(stage.bring(sets.made("pao/props/cryopod.forma"), name="pod", at=(POD[0], POD[1], 0.0)))
    dead = _by_name(stage.bring(sets.made("pao/props/cryopod.forma"), name="dead"))
    blast = stage.bring(sets.made("pao/props/door.forma"), name="door", at=DOOR_AT, turn=180.0)

    # ---- the room: concrete stained by five thousand years of damp, steel gone to rust, dust on everything
    stage.paint("vault_concrete", world.CONCRETE, rough=0.95)
    stage.mottle("vault_concrete", "#4d4b45", scale=0.7, detail=6, bump=0.15, sharp=0.35)
    stage.paint("vault_floor", "#5d5e5a", rough=0.9)
    stage.mottle("vault_floor", "#7c796f", scale=1.3, detail=5, bump=0.08, sharp=0.4)
    stage.paint("vault_steel", world.STEEL, rough=0.55, metal=0.7)
    stage.mottle("vault_steel", world.RUST, scale=1.8, detail=5, sharp=0.65, rough=0.9)
    stage.paint("vault_dark", "#1d1f23", rough=0.6, metal=0.5)
    stage.paint("vault_rust", world.RUST, rough=0.85, metal=0.3)
    stage.mottle("vault_rust", "#3e2416", scale=3.0, detail=6, bump=0.25, sharp=0.5)
    stage.paint("vault_root", world.BARK, rough=0.95)
    stage.mottle("vault_root", "#2f261f", scale=4.0, detail=5, bump=0.4, stretch=(1.0, 1.0, 4.0))
    stage.paint("vault_soil", "#221c17", rough=1.0)
    stage.paint("vault_ice", "#cfe4f2", rough=0.06)
    stage.paint("vault_lamp_dead", "#5c6066", rough=0.5)
    stage.dress(room["vault_amber"], stage.glow("vault_amber", "#ffa03c", 6.0, lights=False))
    stage.paint("door_steel", world.STEEL, rough=0.5, metal=0.75)
    stage.mottle("door_steel", world.RUST, scale=1.2, detail=6, bump=0.2, sharp=0.6, rough=0.9)
    stage.paint("door_dark", "#202226", rough=0.6, metal=0.5)

    # ---- the door: set in the far wall, its back to the room. What door.forma has outside (its
    # own wall, the sign and lamp over it, its ramp down to the valley) is not seen from here.
    for name, part in blast.items():
        if name and name not in ("blast_door", "door_frame", "bunker"):
            stage.hide(part)
    leaf = blast["blast_door"]
    leaf.rotation_mode = "XYZ"
    # Beyond it there is only light: a pale plane that glows, which nothing sees but the camera
    # (it would put the room in its shadow), and the light itself, from the sun outside.
    outside = stage.shape("vault_outside", [[-12, 0, -4], [12, 0, -4], [12, 0, 12], [-12, 0, 12]], [[0, 1, 2], [0, 2, 3]],
                          material=stage.glow("vault_outside", SUNLIGHT, 1.6, lights=False))
    stage.place(outside, at=(0.0, HY + 9.0, 0.0))
    for way in ("visible_diffuse", "visible_glossy", "visible_transmission", "visible_shadow"):
        setattr(outside, way, False)
    sun = stage.sun(at=SUN, strength=0.0, colour=SUNLIGHT, soft=0.4, name="DoorSun")
    spill = _unseen(stage.panel(at=(0.0, HY + 0.4, SILL + 1.6), look=(0.0, 0.0, 0.6), strength=0.0, colour=SUNLIGHT, size=(2.8, 3.0), name="DoorSpill"))

    # ---- Pao's pod, alight
    stage.paint("pod_steel", "#8d96a0", rough=0.45, metal=0.8)
    stage.mottle("pod_steel", world.FROST, scale=2.5, detail=6, sharp=0.55, rough=0.7)
    stage.paint("pod_liner", "#b9c3cb", rough=0.8)
    stage.paint("pod_mattress", "#c9d0d8", rough=0.9)
    stage.paint("pod_ice", "#d8ecf8", rough=0.08)
    stage.paint("pod_frost", world.FROST, rough=0.55)
    strip = stage.glow("pod_glow", world.CYAN, 6.0, lights=False)
    screen = stage.glow("pod_screen", "#0b5a6c", 0.35, lights=False)
    _hoar(stage, "pod_floor_frost")
    leds = stage.glow("pod_led", world.CYAN, 8.0, lights=False)
    rime = _rime(stage, "pod_rime", (0.0, -0.82, 0.58))
    text = stage.glow("ReadoutText", "#8ff6ff", 5.0, lights=False)
    for name in ("pod_crust", "pod_snow"):
        stage.hide(pod[name])
    lid_ = pod["pod_lid"]
    lid_.rotation_mode = "XYZ"
    for name, line, z in (("ReadoutBig", 0.075, 0.035), ("ReadoutSmall", 0.034, -0.095)):
        words = stage.words(name, "", at=_screen(0.0, z), size=line, material=text, turn=(90.0 + TILT, 0.0, TURN), font="mono")
        words.parent = pod[""]
    bpy.context.view_layer.update()
    # Its light: down from under the lid on to whoever lies there (it rides on the lid, and so
    # lights him from behind once the lid is up), up from the strip inside the rim on to the
    # frost, out from the strips round its foot on to the floor, and from the screen.
    within = _unseen(stage.panel(at=_local((0.0, 0.05, 1.22)), look=_local((0.0, 0.05, 0.0)), strength=0.0, colour=world.CYAN, size=(0.6, 1.2), name="PodWithin"), glints=False)
    within.parent, within.matrix_parent_inverse = lid_, lid_.matrix_world.inverted()
    rim = _unseen(stage.panel(at=_local((0.0, -0.95, 0.62)), look=_local((0.0, 0.3, 1.35)), strength=0.0, colour=world.CYAN, size=(1.0, 0.12), name="PodRim"), glints=False)
    up = _unseen(stage.panel(at=_local((0.0, 0.0, 0.6)), look=_local((0.0, 0.0, 2.0)), strength=0.0, colour=world.CYAN, size=(1.25, 1.85), name="PodUp"), glints=False)
    pool = _unseen(stage.panel(at=_local((0.0, 0.0, 0.3)), look=_local((0.0, 0.0, 0.0)), strength=0.0, colour=world.CYAN, size=(2.6, 3.2), name="PodPool"), glints=False)
    glow = _unseen(stage.lamp(at=_local(_screen(0.0, 0.0, 0.35)), strength=0.0, colour="#6fe9ff", size=0.25, name="ScreenLight"), glints=False)
    pod_lights = [(within, 0.5), (rim, 2.0), (up, 4.0), (pool, 5.0), (glow, 3.0)]

    # ---- the dead pods: the same pod, its light gone, iced over; the open ones empty, with snow in them
    stage.paint("pod_steel.001", "#7d858e", rough=0.6, metal=0.7)
    stage.mottle("pod_steel.001", world.FROST, scale=2.0, detail=6, sharp=0.45, rough=0.8)
    stage.paint("pod_liner.001", "#9aa3aa", rough=0.85)
    stage.paint("pod_mattress.001", "#a9b0b7", rough=0.9)
    stage.paint("pod_ice.001", "#d8ecf8", rough=0.1)
    stage.paint("pod_frost.001", world.FROST, rough=0.6)
    stage.paint("pod_glow.001", "#14242a", rough=0.4, glow="#000000", glows=0.0)
    stage.paint("pod_screen.001", "#05080a", rough=0.15, glow="#000000", glows=0.0)
    stage.paint("pod_led.001", "#0b1114", rough=0.3, glow="#000000", glows=0.0)
    _hoar(stage, "pod_floor_frost.001", wide=1.7, long_=2.2)
    _grow(_rime(stage, "pod_rime.001", (0.0, -0.82, 0.58)), 1.0)
    dead_pods = []
    for i, ((x, y), turn, opened) in enumerate(DEAD):
        one = dead if i == 0 else _twin(stage, dead, (x, y, 0.0), turn)
        if i == 0:
            stage.place(dead[""], at=(x, y, 0.0), turn=turn)
        lid_of = one["pod_lid"]
        lid_of.rotation_mode = "XYZ"
        lid_of.rotation_euler = (-math.radians(opened), 0.0, 0.0)
        stage.hide(one["pod_crust"], opened > 0)
        stage.hide(one["pod_snow"], opened <= 0)
        dead_pods.append(one)

    # ---- light: nearly dark, and cold. A faint light from above, so that the dead pods are
    # shapes; the emergency lamp far off by the door; the pod's own cyan.
    top = stage.panel(at=(0.0, 0.0, 3.85), look=(0.0, 0.0, 0.0), strength=150.0, colour="#8ea7c8", size=(11.0, 9.0), name="Top")
    _unseen(top)
    amber = _unseen(stage.lamp(at=(2.55, HY - 0.45, 3.1), strength=12.0, colour="#ff9a3c", size=0.12, name="Amber"))
    stage.sky("#000000")
    stage.air("#0b1520", start=3.0, depth=20.0, thick=0.75)
    stage.bloom(0.35, over=0.9, size=0.6)

    kept = dict(room=room, pod=pod, dead=dead_pods, door=blast, leaf=leaf, lid=lid_, strip=strip, screen=screen, leds=leds, text=text,
                rime=rime, pod_lights=pod_lights, sun=sun, spill=spill, outside=outside, amber=amber,
                amber_glow=bpy.data.materials["vault_amber"],
                vapour=stage.paint("Vapour", "#e4f6ff", rough=1.0, glow="#bff2ff", glows=0.6, see=0.7),
                fog=[stage.place(_fog(stage, "Fog%d" % i, i), at=(POD[0], POD[1], z)) for i, z in enumerate(FOG)],
                dust=stage.paint("VaultDust", "#cfc8b4", rough=1.0))
    stage.kept["set"] = kept
    power(stage, 1.0)
    readout(stage, "4999 Y 364 D", "CRYO 07   POWER 2%")
    frost(stage, 1.0)
    lid(stage, 0.0)
    vapour(stage, -1.0)
    door(stage, 0.0)
    dust(stage, 0.0)
    return kept


# ---------------------------------------------------------------- controls

def power(stage, k):
    """The pod's strips, its readout and the light they give: 1 working, 0 dead. Anything
    between is that much of it: a shot that flickers `k` makes it flicker and fail."""
    kept = stage.kept["set"]
    k = min(1.0, max(0.0, k))
    stage.glows(kept["strip"], 6.0 * k)
    stage.glows(kept["screen"], 0.35 * k)
    stage.glows(kept["leds"], 8.0 * k)
    stage.glows(kept["text"], 5.0 * k)
    for light, full in kept["pod_lights"]:
        stage.lit(light, full * k)


def readout(stage, big, small=""):
    """What the pod's screen says: a big line (12 letters fill it: "4999 Y 364 D") and a small
    one under it (up to 26). The letters glow as brightly as `power` lets them."""
    stage.words("ReadoutBig", big, size=0.075)
    stage.words("ReadoutSmall", small, size=0.034)


def frost(stage, k):
    """Frost on the inside of Pao's lid: 1 frozen white over all of it, 0 clear. Between, it has
    gone from over his face first, and from the rest last, with a ragged edge."""
    _grow(stage.kept["set"]["rime"], min(1.0, max(0.0, k)))


def lid(stage, open_):
    """Pao's lid: 0 shut, 1 fully open (OPEN degrees up, about its hinge at the head of the pod)."""
    stage.kept["set"]["lid"].rotation_euler = (-math.radians(OPEN * min(1.0, max(0.0, open_))), 0.0, 0.0)


# The cold breath: a glitter of ice motes, born round the rim where the lid lifts from it (more
# of them at the foot, which lifts first) and inside the pod, thrown out slowly and a little up,
# then sinking as the air holds them back; and under them fog, that pools on the floor and creeps
# out over it. Both are worked out from the time alone.
def _breath(n=4000, seed=11):
    rng = np.random.default_rng(seed)
    s = np.where(rng.uniform(size=n) < 0.7, rng.uniform(math.pi, 2 * math.pi, n), rng.uniform(0.0, math.pi, n))
    x, y = 0.78 * np.cos(s), 0.78 * np.sin(s) + 0.3 * np.sign(np.sin(s))           # round the rim: a stadium, as in cryopod.forma
    inside = rng.uniform(size=n) < 0.35
    x, y = np.where(inside, x * rng.uniform(0.2, 0.9, n), x), np.where(inside, y * rng.uniform(0.2, 0.9, n), y)
    at = np.stack([POD[0] + x, POD[1] + y, np.where(inside, 0.8, 0.72)], axis=1)
    return fx.burst(n, seed=seed + 1, at=at, speed=0.3, up=0.25, spread=(0.04, 0.04, 0.06), size=(0.003, 0.009), life=(2.0, 5.0), within=1.6)


_THROW = _breath()
FOG = (0.03, 0.11, 0.22)                    # the heights of the fog's layers


def _fog(stage, name, seed):
    """A layer of fog lying over the floor: a disc, clear at its edge and in wisps, that a
    4D noise moves through as time goes on. `vapour` sets how far it has spread ("Spread"),
    how thick it is ("Amount") and where its wisps have drifted to ("Drift")."""
    import bpy
    a = np.linspace(0.0, 2 * math.pi, 48, endpoint=False)
    corners = np.concatenate([[[0.0, 0.0, 0.0]], np.stack([3.2 * np.cos(a), 3.2 * np.sin(a), np.zeros(48)], axis=1)])
    triangles = [[0, 1 + i, 1 + (i + 1) % 48] for i in range(48)]
    m = bpy.data.materials.new(name)
    tree = m.node_tree
    tree.nodes.clear()
    new, link = tree.nodes.new, tree.links.new
    out = new("ShaderNodeOutputMaterial")
    where = new("ShaderNodeTexCoord")
    flat = new("ShaderNodeVectorMath")
    flat.operation = "MULTIPLY"
    flat.inputs[1].default_value = (1.0, 0.8, 0.0)              # the pod is longer than it is wide
    far = new("ShaderNodeVectorMath")
    far.operation = "LENGTH"
    spread = new("ShaderNodeMath")
    spread.operation = "DIVIDE"
    spread.name = "Spread"
    edge = new("ShaderNodeMapRange")
    edge.inputs["From Min"].default_value, edge.inputs["From Max"].default_value = 1.0, 0.35
    wisps = new("ShaderNodeTexNoise")
    wisps.noise_dimensions = "4D"
    wisps.inputs["Scale"].default_value = 1.4
    wisps.inputs["Detail"].default_value = 5.0
    wisps.inputs["Roughness"].default_value = 0.6
    drift = new("ShaderNodeValue")
    drift.name = "Drift"
    thin = new("ShaderNodeMapRange")
    thin.inputs["From Min"].default_value, thin.inputs["From Max"].default_value = 0.4, 0.72
    amount = new("ShaderNodeValue")
    amount.name = "Amount"
    both = new("ShaderNodeMath")
    both.operation = "MULTIPLY"
    all_ = new("ShaderNodeMath")
    all_.operation = "MULTIPLY"
    pale = new("ShaderNodeBsdfDiffuse")
    pale.inputs["Color"].default_value = (0.75, 0.88, 0.95, 1.0)
    shine = new("ShaderNodeEmission")
    shine.inputs["Color"].default_value = (0.55, 0.85, 1.0, 1.0)
    shine.inputs["Strength"].default_value = 0.04
    lit = new("ShaderNodeAddShader")
    clear = new("ShaderNodeBsdfTransparent")
    mix = new("ShaderNodeMixShader")
    link(where.outputs["Object"], flat.inputs[0])
    link(flat.outputs["Vector"], far.inputs[0])
    link(far.outputs["Value"], spread.inputs[0])
    link(spread.outputs["Value"], edge.inputs["Value"])
    link(where.outputs["Object"], wisps.inputs["Vector"])
    link(drift.outputs["Value"], wisps.inputs["W"])
    link(wisps.outputs["Fac"], thin.inputs["Value"])
    link(edge.outputs["Result"], both.inputs[0])
    link(thin.outputs["Result"], both.inputs[1])
    link(both.outputs["Value"], all_.inputs[0])
    link(amount.outputs["Value"], all_.inputs[1])
    link(pale.outputs["BSDF"], lit.inputs[0])
    link(shine.outputs["Emission"], lit.inputs[1])
    link(all_.outputs["Value"], mix.inputs["Factor"])
    link(clear.outputs["BSDF"], mix.inputs[1])
    link(lit.outputs["Shader"], mix.inputs[2])
    link(mix.outputs["Shader"], out.inputs["Surface"])
    drift.outputs[0].default_value = seed * 3.1
    layer = stage.shape(name, corners, np.asarray(triangles), material=m)
    layer.visible_shadow = False
    return layer


def vapour(stage, t):
    """The cold breath that spills out of Pao's pod, `t` seconds after the lid starts to open:
    a glitter of ice that pours over the rim and sinks, and fog that pools round the pod and
    creeps out over the floor. Nothing before 0; it has thinned away by 9."""
    kept = stage.kept["set"]
    places, there = fx.fly(_THROW, t, pull=0.4, air=1.2, floor=0.015)
    sizes = fx.fade(_THROW, t, at_end=0.4)
    there &= t >= 0
    if not there.any():                     # nothing to show: one mote, out of sight under the floor
        stage.motes("Vapour", np.array([[0.0, 0.0, -10.0]]), np.array([0.001]), material=kept["vapour"])
    else:
        stage.motes("Vapour", places[there], sizes[there], material=kept["vapour"], turn=_THROW["turn"][there])
    thick = fx.smooth(t, 0.2, 1.6) * (1.0 - fx.smooth(t, 4.5, 4.5))
    for i, layer in enumerate(kept["fog"]):
        nodes = layer.active_material.node_tree.nodes
        nodes["Spread"].inputs[1].default_value = 0.9 + 0.55 * max(0.0, t) ** 0.8 * (1.0 - 0.3 * i)
        nodes["Amount"].outputs[0].default_value = thick * (0.85 - 0.22 * i)
        nodes["Drift"].outputs[0].default_value = 3.1 * i + 0.12 * t
        stage.hide(layer, thick <= 0.0)


def door(stage, open_):
    """The blast door: 0 shut, and the room dark; 1 wide open (DOOR_OPEN degrees, swung away
    from the room). The light from outside comes through whatever gap there is, and the door
    itself throws the shadow that makes it a wedge."""
    kept = stage.kept["set"]
    k = min(1.0, max(0.0, open_))
    kept["leaf"].rotation_euler = (0.0, 0.0, -math.radians(DOOR_OPEN * k))
    gap = math.sin(math.radians(min(90.0, DOOR_OPEN * k)))
    stage.lit(kept["sun"], 4.0 if k > 0.002 else 0.0)
    stage.lit(kept["spill"], 25.0 * gap)


def dust(stage, t):
    """Dust hanging in the air of the room, wandering slowly: it shows where light falls on it."""
    places, sizes = fx.hang(900, 21, (-HX + 0.5, -HY + 0.5, 0.2), (HX - 0.5, HY + 0.6, HZ - 0.4), t, speed=0.03, size=(0.003, 0.008))
    stage.motes("VaultDust", places, sizes, material=stage.kept["set"]["dust"])


def lamp(stage, k):
    """The amber emergency lamp by the door: 1 as it is, 0 out."""
    kept = stage.kept["set"]
    k = min(1.0, max(0.0, k))
    stage.lit(kept["amber"], 12.0 * k)
    stage.glows(kept["amber_glow"], 6.0 * k)


# ---------------------------------------------------------------- views

def _state(stage, power_=1.0, frost_=1.0, lid_=0.0, vapour_=-1.0, door_=0.0, lamp_=1.0, says=("4999 Y 364 D", "CRYO 07   POWER 2%")):
    """Everything the controls set, at once: the views of a tour share one stage, so each sets
    all of it."""
    power(stage, power_)
    readout(stage, *says)
    frost(stage, frost_)
    lid(stage, lid_)
    vapour(stage, vapour_)
    door(stage, door_)
    lamp(stage, lamp_)
    dust(stage, stage.t)


VIEWS = {
    "readout": dict(at=(2.11, -3.52, 1.3), look=(0.75, -2.75, 1.02), lens=35, pao=_lying(),
                    do=lambda stage, t: _state(stage, frost_=0.88)),
    "face": dict(at=(0.1, -3.75, 2.25), look=(0.0, -2.75, 1.05), lens=50, pao=_lying(),
                 do=lambda stage, t: _state(stage, frost_=0.45)),
    "wake": dict(at=(0.7, -5.6, 1.55), look=(0.0, -2.8, 1.05), lens=32, pao=dict(acting.clip("sit")(0.0), **PLACES["sit"]),
                 t=1.2, do=lambda stage, t: _state(stage, power_=0.8, frost_=0.0, lid_=1.0, vapour_=t)),
    "rows": dict(at=(7.3, -5.6, 3.9), look=(-1.0, 1.0, 0.6), lens=20, pao=_lying(),
                 do=lambda stage, t: _state(stage)),
    "door": dict(at=(0.45, 1.5, 1.35), look=(0.0, 6.5, 2.1), lens=26,
                 pao=dict(arm_l=mf.arm(70, 40, 0, 10), arm_r=mf.arm(70, 40, 0, 10), **PLACES["door"]),
                 do=lambda stage, t: _state(stage, power_=0.0, frost_=0.0, lid_=1.0, door_=0.5)),
    "dark": dict(at=(7.3, -5.6, 3.9), look=(-1.0, 1.0, 0.6), lens=20, pao=_lying(),
                 do=lambda stage, t: _state(stage, power_=0.0)),
}
