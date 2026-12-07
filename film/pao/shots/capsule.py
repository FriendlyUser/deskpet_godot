"""Panting from the climb, he finds the capsule glowing on its table and brings it up to his mouth, to eat it.

S05. Medium close-up on the loft's "hug" axis (VIEWS["hug"]): Pao behind the capsule's table,
the seed glowing on it low in the foreground, his face in a pool of the lantern's gold and the
room falling away into the dark round him, and over his right shoulder (our left), through the
broken corner, the cracked pane: a round pane in its ring, its cracks a cold grey star, still.
The camera pushes in slowly, and goes on pushing through S07, as one set-up: `hug` gives it for
both shots.

He comes up into the light bent double and panting from the climb, ears flopping; sees the
seed and stops dead, pupils huge; leans in and sniffs; smacks his lips; lifts the capsule off
its table in both paws and brings it up to his mouth, beside his muzzle, tipped away from him;
his head bows into it, his mouth opens for a bite an inch from the glass, his breath rolls over
it, and his eyes are on it, hungry, and still: S06 is what he sees.

The lantern hangs outside the round window, behind the camera, as the set has it: its swing is
seen as its gold sliding over him (the set's key light is swung with it, and narrowed to a pool
on him and the capsule; a gold rim from above and behind edges his ears and shoulders). The
capsule stands at the near edge of its table, not in its middle as the set has it, so that his
short arms reach it, and at his right hand, so that it stands beside his face and not in front
of his mouth; and the table is lower than the set has it, so that the capsule stands below his
face, not across it. The failing pane is cheated nearer and turned to the camera, so that it is
whole in the picture (cheat_pane); the drawings on the wall are faded, so that the seed's green
is the only green; and the dome's air in the gaps is a dim slate, not the set's blue.
"""
import math

import numpy as np

from kit import fx
from kit.panda import mf

from .. import moves, props, world
from ..sets import loft

FRAMES = 90
SET = "loft"
CUES = {"rises": 0.000, "sees": 0.625, "sniff": 1.250, "smack": 1.875, "lifts": 2.167, "mouth": 2.917}
STILLS = (0.1, 0.8, 1.4, 1.95, 2.4, 2.75, 3.1, 3.35, 3.65)

# ---------------------------------------------------------------- where he is, and the camera

HEADING = -60.0                                             # square on to the camera, as VIEWS["hug"] has him
# He stands a little to his left of the set's mark behind the capsule's table (to our right),
# and the capsule at his right hand: so that in the picture it stands beside his face, low,
# and not in front of his mouth, where its little hanger read as a baby's bottle at his lips.
# The camera is set from his mark, so it moves with him.
ASIDE = 0.2
HERE = np.array(loft.PLACES["capsule"]["at"], float) + ASIDE * np.array([math.cos(math.radians(HEADING)), math.sin(math.radians(HEADING)), 0.0])
FORWARD = np.array([math.sin(math.radians(HEADING)), -math.cos(math.radians(HEADING)), 0.0])
_hug = np.array(loft.VIEWS["hug"]["at"], float) - HERE
AXIS = np.array([_hug[0], _hug[1], 0.0]) / math.hypot(_hug[0], _hug[1])   # from him to the camera, level
LEFT = np.array([AXIS[1], -AXIS[0], 0.0])                  # our left, as the camera sees him: his right

# The push: from FAR metres to NEAR, over PUSH seconds of the story (S05, the insert S06, and
# S07 to its frame 90), eased in and out. The camera is a little under his face and looks up at
# it, a little to his right, so that he is right of the middle and the pane is in the upper left.
FAR, NEAR, PUSH = 1.9, 1.45, 10.0
HIGH, AIM, SIDE = 0.62, 0.86, 0.1
LENS = 32.0                                                 # the pane falls out of a longer lens's picture
BLUR = 1.6                                                  # the pane soft behind him, but its cracks still read
EYES = (0.27, 0.80)                                         # his eyes, from his feet: so far forward, and so high


def own(x, y, z):
    """A place given in Pao's own terms (x to our right as he faces us, -y forwards, z up, from
    between his feet) as a place in the set."""
    h = math.radians(HEADING)
    return HERE + np.array([x * math.cos(h) - y * math.sin(h), x * math.sin(h) + y * math.cos(h), z])


def hug(tau, focus=None):
    """The camera, `tau` seconds into the set-up (S05's own time; S07's plus 6.25): pushing in
    on him along the hug axis until tau = PUSH, then still. Focused on his eyes, or on `focus`."""
    far = fx.mix(FAR, NEAR, fx.smooth(tau, 0.0, PUSH))
    at = HERE + AXIS * far + np.array([0.0, 0.0, HIGH])
    look = HERE + np.array([0.0, 0.0, AIM]) + LEFT * SIDE
    eyes = HERE + FORWARD * EYES[0] + np.array([0.0, 0.0, EYES[1]])
    return dict(at=tuple(at), look=tuple(look), lens=LENS, focus=tuple(eyes if focus is None else focus), blur=BLUR)


def behind(t):
    """How far behind his mark he stands: a stride, as he comes up the last step; then on it;
    then STEP, as he steps back from the table with the capsule."""
    return 0.12 * (1.0 - fx.smooth(t, 0.05, 0.5)) + STEP * fx.smooth(t, CUES["lifts"] + 0.36, 0.38)


def camera(t):
    # Focused on his eyes, wherever he stands.
    return hug(t, focus=tuple(own(0.0, behind(t) - EYES[0], EYES[1])))


# ---------------------------------------------------------------- the capsule on its table

# Where it stands: near the edge of its table nearest him (the table's middle is 0.52 m in
# front of him, past the reach of his short arms) and at his right hand, 0.1 m from the
# table's middle, turned as he is, so that its readout faces him. It stands as high as his
# nose: in front of him, from this low camera, it would hide his mouth.
TABLE = (-0.19, -0.43)
# The table is lower for this set-up than the set has it (a cheat, for S05 and S07 only), so
# that the capsule stands below his face in the picture: at the set's height its ring was
# level with his eyes, and as he turned to it, it hid one of them. It is all but out of the
# picture, under the capsule.
TOP = 0.35
# The middle of his paws as he holds it up under his chin, from his feet: its top a paw's width
# under his open mouth (held higher, its little hanger was in his mouth, and it read as a
# baby's bottle). He steps back from the table with it, STEP, so that it clears the table's
# edge and he can hold it so low. (S05 itself now ends on the bite, BITE_AT, below; S06 holds it
# here, upright.)
UP_AT = (0.0, -0.36, 0.58)
STEP = 0.08

# His arms, found with the model's own reach (mf.reach) for his paws either side of the glass,
# started from the arms the shot had when the capsule stood in front of him. Each is (raised,
# forward, across, bent, rolled); none bends past 26.
REACH = dict(arm_l=(33.51, 61.75, 67.0, 20.0, 0.0), arm_r=(24.44, 70.0, 83.62, 20.0, 0.0))    # on it at the (lowered) table, bowed 17 and turned 18 to it
OUT = dict(arm_l=(20.51, 55.5, 37.94, 20.0, 0.0), arm_r=(1.56, 67.06, 70.0, 20.0, 0.0))       # on the way to it, open wide, bowed 10 and turned 10
GAPE = 0.62                         # how wide his mouth is for the bite: a bite's, as the model bites (wider, it is the model's yawn)
# The bite (S05 ends, and S07 begins, so): he brings it up to his mouth and holds it there,
# beside his muzzle on his right (our left), his head bowed into it and his mouth open for a bite
# an inch from its glass, his eyes fixed on it, hungry. His paws hold it low on its glass, HOLD
# up it, so that the glass above them is level with his mouth; and it is tipped outwards, TIP,
# its top away from his face, so that its ring points away from his lips (level, the ring at his
# lips read as a baby's bottle). His body is turned to it, TURNED; his head bowed into it,
# BOWED_IN, and turned, TO_IT, on that. (Held up under his chin, his head tipped back and his
# eyes shut in bliss, it read as awe or a yawn, not as a starving panda about to eat.)
BITE_AT = (-0.12, -0.34, 0.44)      # the middle of his paws there, from his feet
HOLD = 0.06
TIP = 25.0
TURNED = -12.0
BOWED_IN = 12.0
TO_IT = 0.0
EYES_ON = 2.0                       # his eyes go this much further to it than look_at's: from below, eyes turned down seem to look at us
BITE = dict(arm_l=(11.68, 32.24, 59.0, 28.0, 0.0), arm_r=(9.68, 49.99, 71.0, 22.0, 0.0))     # found with the model's reach, as the others
# On the way there: lifted clear of the table, beside his face and not in front of his mouth,
# held by the middle of its glass and already tipped a little, LIFTED_TIP.
LIFTED_AT = (-0.15, -0.40, 0.55)
LIFTED_TIP = 15.0
LIFTED = dict(arm_l=(27.12, 50.81, 59.0, 28.0, 0.0), arm_r=(20.62, 61.49, 77.12, 28.0, 0.0))   # bowed 6 and turned 10
BLISS = 0.0                         # how far his lower lids come up in bliss there: none (it is hunger, not bliss)
SEED_ON_TABLE = own(TABLE[0], TABLE[1], TOP + props.SEED)


def tipped(z):
    """A place on the jar's axis, `z` up it from its foot, as he holds it at his mouth: from his feet."""
    a = math.radians(TIP)
    return np.array(BITE_AT) + np.array([-math.sin(a), 0.0, math.cos(a)]) * (z - HOLD)


SEED_BITE = own(*(tipped(props.SEED) + [0.0, STEP, 0.0]))
SEED_RAISED = own(LIFTED_AT[0], LIFTED_AT[1], LIFTED_AT[2] - props.GRIP + props.SEED)
GLASS_BITE = own(*(tipped(0.2) + [0.0, STEP, 0.0]))      # the glass beside his mouth, where his eyes are


def on_table(stage, capsule):
    """The capsule standing on its table, as this shot has it; gives its place (4 x 4)."""
    put = props._moved(*own(TABLE[0], TABLE[1], TOP)) @ props._turn(0.0, 0.0, HEADING)
    capsule["capsule"].matrix_world = props._matrix(put)
    stage.hide(capsule["capsule"], False)
    return put


def lower_table(stage):
    """The capsule's table, squashed down from the deck so that its top is TOP high (see TOP)."""
    from mathutils import Matrix
    table = stage.kept["set"]["loft"]["loft_stand"]
    table.matrix_world = Matrix.Diagonal((1.0, 1.0, TOP / loft.STAND[2], 1.0)) @ table.matrix_world


def to_mouth(stage, capsule, k, tip=None):
    """The capsule in his paws, between them: `k` 0, upright and held GRIP up its glass, as carry
    holds it; `k` 1, as he holds it at his mouth, HOLD up its glass and tipped outwards, TIP (or
    by `tip` degrees, if given)."""
    body = props._np(stage.socket("body"))
    upright = np.eye(4)
    upright[:3, :3] = body[:3, :3]
    middle = 0.5 * (props._np(stage.socket("palm_l"))[:3, 3] + props._np(stage.socket("palm_r"))[:3, 3])
    put = props._moved(*middle) @ upright @ props._turn(0.0, -(TIP * k if tip is None else tip), 0.0) @ props._moved(0.0, 0.0, -fx.mix(props.GRIP, HOLD, k))
    capsule["capsule"].matrix_world = props._matrix(put)
    stage.hide(capsule["capsule"], False)


def between(stage, capsule, a, k):
    """The capsule part way from a place (4 x 4) to where carry has just put it: the two are
    blended as a cinema blends them, without a jump."""
    from mathutils import Matrix
    b = capsule["capsule"].matrix_world.copy()
    capsule["capsule"].matrix_world = Matrix([list(r) for r in a]).lerp(b, k)


# ---------------------------------------------------------------- the lantern, and its light on him

SWAY = np.array([-0.469, 0.884, 0.0])                       # the way its gold slides over him as it swings: across the picture


def swing(tau):
    """How far the lantern has swung, in degrees, `tau` seconds into the set-up: still rocking
    from the climb as S05 begins, and settling."""
    return 6.0 * math.cos(2 * math.pi * tau / 2.1) * math.exp(-tau / 2.6)


def lantern(stage, k, degrees):
    """The lantern, burning `k` and swung so far; and its gold on him swung with it (the set's
    key light, which loft.lantern leaves where it is)."""
    loft.lantern(stage, k, degrees)
    a = math.sin(math.radians(degrees))
    loft._aim_at(stage.kept["set"]["key"], tuple(np.add(loft.KEY, SWAY * 1.0 * a)), tuple(np.add(loft.KEY_LOOK, SWAY * 0.3 * a)))


# Here (S05 and S07) its gold on him slides further than lantern() slides it, SLIDES times (where
# it is from, where it falls), and waxes and wanes with the swing, SWING_GLOWS for each unit of the
# sine of it: slid only as far as the lantern goes, it hardly moved, and the swing was not seen.
SLIDES = (4.0, 1.2)
SWING_GLOWS = 1.5


def swung(stage, degrees):
    """For tick(), after lantern(): the lantern's gold on him slid as it swings so far (SLIDES);
    gives what to multiply how it burns by, for light()."""
    a = math.sin(math.radians(degrees))
    loft._aim_at(stage.kept["set"]["key"], tuple(np.add(loft.KEY, SWAY * SLIDES[0] * a)), tuple(np.add(loft.KEY_LOOK, SWAY * SLIDES[1] * a)))
    return 1.0 + SWING_GLOWS * max(-0.3, min(0.3, a))


def cap_ring(stage):
    """A thin cyan band round the lantern's cap, the caretakers' strip, as on his pod and the
    capsule: the set has none. It hangs from the lantern, so it swings with it."""
    rig = stage.kept["set"]["rig"]
    glow = stage.glow("lantern_band", world.CYAN, 6.0, lights=False)
    corners, tris = props._band(0.0372, -0.058, -0.046)
    ring = stage.shape("lantern_band", corners, tris, material=glow)
    ring.visible_shadow = False
    return props._hang(ring, rig["lantern"])


# ---------------------------------------------------------------- the pane's glow, and his eyes' shine

# The set's cracks glow 2.2: over his shoulder, from S05 to the creak in S07, they were the
# brightest thing in the picture and took the eye from his face. Here they are a cold
# grey-white star, CRACKS, until they spread (S07 brings them up to the set's glow).
CRACKS = 0.18
# His eyes are painted wet (kit.panda: their "shine"), and from this camera they mirrored the
# set's big gold key: it filled an eye, and under a shut lid it read as an open eye (in S07's
# hug, a wink). So here they shine less, GLOSS (the model's is 0.12, its fur 0.85), and not at
# all as his lids shut.
GLOSS = 0.4


# They are grey-white until they spread: cold, and still, at about half his face's brightness.
CRACKS_GREY = "#b9c3cf"
# The dome's air, as it shows through the gaps between the planks and round the broken corner:
# the set's blue (BLUE_AIR) glowed in the gaps behind him like strips of neon. Here, until the
# alarm, it is a dim slate, and the room falls away into the dark round him.
SLATE = "#323c4e"


def cracks(stage, k=0.0):
    """How brightly the pane's cracks glow: CRACKS at `k` 0, as the set has them at 1; and grey,
    going to the set's white as they spread."""
    stage.glows(stage.kept["set"]["cracks"], strength=fx.mix(CRACKS, 2.2, k), hue=loft._hex(fx.mix(loft._rgb(CRACKS_GREY), loft._rgb("#f4f8ff"), k)))


# ---------------------------------------------------------------- the pane, cheated near

# The pane that fails is far off through the broken corner and nearly edge on to us: as the set
# has it, it was a ragged sliver cut by the top of the picture, and its burst a change of texture
# in a corner. For this set-up (S05 and S07) it is cheated nearer and turned to the camera: a
# round pane in a dark ring, whole over his right shoulder (the upper left of the picture, clear
# of its top) before it goes; and the set's cracks, frost, shards, jets and mist are made over it
# as the set makes them over the real one, which is hidden. Its middle; the way into the dome from
# it (towards the room, and down: it is a roof pane); how big it is, and its ring.
PANE_AT = (6.819, 6.436, 3.26)
PANE_IN = (-0.579, -0.527, -0.622)
PANE_R = 0.55
RIM = 0.08


def pane_frame():
    """The cheated pane, in the terms loft._pane_frame gives the set's."""
    inward = np.array(PANE_IN, float) / np.linalg.norm(PANE_IN)
    across = np.cross(inward, [0.0, 0.0, 1.0])
    across /= np.linalg.norm(across)
    up = np.cross(across, inward)
    a = np.linspace(0.0, 2 * math.pi, 16, endpoint=False)
    return dict(middle=np.array(PANE_AT, float), inward=inward, across=across, up=up,
                outline=np.stack([PANE_R * np.cos(a), PANE_R * np.sin(a)], axis=1), inner=0.01)


def cheat_pane(stage):
    """For dress(): hides the set's failing pane and puts the cheated one (pane_frame) in its
    place, in its ring; the set's cracks, shards, jets and mist are made over it."""
    kept = stage.kept["set"]
    stage.hide(kept["pane"])
    frame = pane_frame()
    n = 48
    a = np.linspace(0.0, 2 * math.pi, n, endpoint=False)

    def round_(r, out=0.0):
        return frame["middle"] + frame["inward"] * out + r * (np.cos(a)[:, None] * frame["across"] + np.sin(a)[:, None] * frame["up"])
    i = np.arange(n)
    j = (i + 1) % n
    glass = stage.shape("CapsulePane", np.vstack([frame["middle"], round_(PANE_R)]), np.stack([np.zeros(n, int), 1 + i, 1 + j], axis=1),
                        material=stage.paint("CapsulePaneGlass", "#0b0f16", rough=0.12, coat=0.6, see=0.55))     # dark glass, the stars faint through it
    rim = stage.shape("CapsulePaneRim", np.vstack([round_(PANE_R - 0.03, 0.02), round_(PANE_R + RIM, 0.02)]),
                      np.concatenate([np.stack([i, j, n + j], axis=1), np.stack([i, n + j, n + i], axis=1)]),
                      material=stage.paint("CapsulePaneRim", "#3a3e44", rough=0.4, metal=0.7))
    for thing in (glass, rim):
        thing.visible_shadow = False
    kept.update(pane=glass, frame=frame, lines=loft._cracks(frame), shards=loft._shards(frame, n=30), jets=loft._jets(frame),
                puffs=loft._puffs(frame), gust=loft._gust(frame))


# ---------------------------------------------------------------- the light on him

# These are the warmest frames of the film. The set's gold at the capsule's table (its key: 35 W,
# in a cone 62 degrees wide) lit his face near neutral, and the wall behind him as much as him;
# here it is a pool from above, KEY_HERE watts in a cone KEY_CONE wide, on his head and the
# capsule, and the room falls away into the dark round it: the lantern's spill through the window
# and the dome's light from the roof are less (SPILL_HERE, FILL_HERE). A gold rim edges his black
# ears and shoulders against the dark planks: a lamp behind his head, a little over his ears,
# between him and the wall (RIM_FROM, in his own terms, as `own` takes them), aimed forwards past
# his neck towards the camera (RIM_TO), in a wide cone (RIM_CONE), so that it grazes the tops of
# his ears and his outline, and warms the planks just behind him, which his ears and shoulders
# are seen dark against. (Hung a metre over him, it only lit his crown from above; level with
# his ears, his ear all but touched it as he turned to the window in S07.)
KEY_HERE, KEY_CONE = 90.0, 38.0
SPILL_HERE, FILL_HERE = 40.0, 8.0
RIM_FROM, RIM_TO, RIM_HERE, RIM_CONE = (0.05, 0.40, 1.25), (-0.1, -0.6, 0.85), 90.0, 110.0
# The seed's green, on his cheek and chin: a small lamp in the glass, as strong as it glows.
GREEN_LAMP = 0.25
# The drawings on the wall, faded for this set-up (as much colour as they have, and as bright),
# so that the seed's green is the only green and nothing outshines his face.
SOFT = (0.38, 0.7)


def warm(stage):
    """For dress(): the key narrowed, and the rim and the seed's lamp added."""
    kept = stage.kept["set"]
    kept["key"].data.spot_size = math.radians(KEY_CONE)
    kept["rim"] = loft._unseen(stage.spot(at=tuple(own(*RIM_FROM)), look=tuple(own(*RIM_TO)), strength=0.0, colour=world.GOLD, cone=RIM_CONE, edge=0.4, size=0.06,
                                          name="CapsuleRim"))
    kept["seed_lamp"] = loft._unseen(stage.lamp(at=(0.0, 0.0, -60.0), strength=0.0, colour=world.GREEN, size=0.03, name="CapsuleSeedLamp"))


def light(stage, k, alarm_on=False):
    """For tick(), after the lantern and the alarm: the lantern's gold here, burning `k`."""
    kept = stage.kept["set"]
    stage.lit(kept["key"], KEY_HERE * k)
    stage.lit(kept["spill"], SPILL_HERE * k)
    stage.lit(kept["rim"], RIM_HERE * k)
    if not alarm_on:
        stage.lit(kept["fill"], FILL_HERE)


def seed_lamp(stage, capsule, k):
    """For tick(), after the capsule is placed: the seed's lamp in its glass, glowing `k`."""
    m = props._np(capsule["capsule"].matrix_world)
    stage.kept["set"]["seed_lamp"].location = tuple((m @ np.array([0.0, 0.0, props.SEED, 1.0]))[:3])
    stage.lit(stage.kept["set"]["seed_lamp"], GREEN_LAMP * k)


def soften(stage, things, saturation=SOFT[0], value=SOFT[1]):
    """For dress(): pictures faded, their colours greyed (`saturation`) and dimmed (`value`)."""
    for thing in things:
        tree = thing.active_material.node_tree
        paper = tree.nodes.get("Picture")
        if paper is None:
            continue
        to = [link.to_socket for link in tree.links if link.from_node == paper and link.from_socket.name == "Color"]
        hsv = tree.nodes.new("ShaderNodeHueSaturation")
        hsv.inputs["Saturation"].default_value = saturation
        hsv.inputs["Value"].default_value = value
        tree.links.new(paper.outputs["Color"], hsv.inputs["Color"])
        for socket in to:
            tree.links.new(hsv.outputs["Color"], socket)


def wet(stage, pose):
    """How wet his eyes look, with his lids as `pose` has them: GLOSS open, dull as fur shut.
    (His nose shines with them: it is painted with the same shine.)"""
    import bpy
    fur = bpy.data.materials.get("Fur")
    if fur is None or pose is None:
        return
    shut = sum(min(1.0, upper + lower) for upper, lower in pose.get("eyes", ((0.0, 0.0), (0.0, 0.0)))) / 2.0
    for node in fur.node_tree.nodes:
        if node.type == "MAP_RANGE":
            node.inputs["To Max"].default_value = fx.mix(GLOSS, 0.85, fx.smooth(shut, 0.25, 0.4))


# ---------------------------------------------------------------- the mist from the cracked pane

def thread(stage, tau, k):
    """A thin thread of mist from the crack, out into the dark beyond the pane: the dome bleeding
    air. `k` is how thick it is (1 as it was in S03, more as the cracks spread)."""
    frame = stage.kept["set"]["frame"]
    height = frame["outline"][:, 1].max() - frame["outline"][:, 1].min()
    hole = frame["middle"] + frame["up"] * loft.GIVES * height - frame["inward"] * (frame["inner"] + 0.03)
    every = 0.06 / max(k, 0.3)
    takes = 2.0
    born = np.arange(math.floor((tau - takes) / every), math.floor(tau / every) + 1)
    age = tau - born * every
    keep = (age >= 0) & (age < takes)
    born, age = born[keep], age[keep]
    u = age / takes
    # Out through the crack, and so up: the pane is a roof pane, nearly level, so seen from in
    # here the thread rises from the star into the sky beyond, leaning a little across.
    out = -frame["inward"] + frame["across"] * 0.25
    wander = np.stack([np.sin(1.7 * born + 2.1 * u), np.cos(1.3 * born + 1.6 * u)], axis=1)
    at = hole + out[None, :] * (2.6 * u)[:, None] + (frame["across"][None, :] * wander[:, :1] + frame["up"][None, :] * wander[:, 1:]) * (0.25 * u)[:, None]
    size = (0.2 + 0.9 * u) * (0.8 + 0.4 * (born % 7) / 6.0) * (0.7 + 0.3 * k)
    thick = 0.3 * k * np.clip(age / 0.15, 0.0, 1.0) * (1.0 - u) ** 1.5
    loft._streaks(stage, "CapsuleThread", at, size, np.broadcast_to(out, at.shape), 2.0, thick)


# ---------------------------------------------------------------- his breath

def breath(stage, t, start, n=16, seed=3, onto=None):
    """A puff of warm breath out of his open mouth, rolling down over the capsule and thinning:
    soft streaks of the room's mist, from `start` (nothing before it). With `onto` (a place in
    the set), it rolls out that way, onto the glass beside his mouth."""
    u = t - start
    if u < 0.0 or u > 1.6 or stage.pao is None:
        loft._nothing(stage, "CapsuleBreath")
        return
    lips = props._np(stage.socket("lips"))[:3, 3]
    ahead = props._np(stage.pao.matrix_world)[:3, :3] @ np.array([0.0, -1.0, 0.0])
    rng = np.random.default_rng(seed)
    born = rng.uniform(0.0, 0.35, n)
    age = np.clip(u - born, 0.0, None)
    alive = (u >= born) & (age < 1.2)
    if not alive.any():
        loft._nothing(stage, "CapsuleBreath")
        return
    # Out and down, to the capsule's top a paw's width below his mouth, and on down its glass.
    if onto is None:
        way = ahead[None, :] * rng.uniform(0.35, 0.55, (n, 1)) + np.array([0.0, 0.0, -0.45]) + rng.normal(0.0, 0.08, (n, 3))
    else:
        to = np.asarray(onto, float) - lips
        to /= np.linalg.norm(to)
        way = to[None, :] * rng.uniform(0.3, 0.45, (n, 1)) + np.array([0.0, 0.0, -0.15]) + rng.normal(0.0, 0.06, (n, 3))
    slows = (1.0 - np.exp(-2.2 * age)) / 2.2
    at = lips + ahead * 0.03 + way * slows[:, None] + np.array([0.0, 0.0, 0.04]) * age[:, None] ** 2
    size = 0.03 + 0.08 * np.sqrt(age)
    # Unseen until it is clear of his mouth (thick there, it read as something in his mouth),
    # and so thin that the glass shows through it.
    thick = 0.13 * np.clip((age - 0.1) / 0.3, 0.0, 1.0) * np.clip(1.0 - age / 1.2, 0.0, 1.0) ** 1.5
    loft._streaks(stage, "CapsuleBreath", at[alive], size[alive], way[alive], 1.3, thick[alive])


# ---------------------------------------------------------------- his acting

def pant(t, amount):
    """Panting from the climb: quick deep breaths, mouth open, belly heaving, ears flopping
    with each breath. Gives what to add to a pose."""
    if amount <= 0.0:
        return {}
    beat = math.sin(2 * math.pi * 2.7 * t)
    flop = math.sin(2 * math.pi * 2.7 * t - 0.9)
    # Big enough to read on a phone: the mouth well open, the chest and head heaving with it.
    return dict(breath=amount * (0.8 + 0.8 * beat), plump=amount * 0.04 * beat, mouth=amount * (0.42 + 0.14 * beat),
                head_nod=amount * 3.0 * beat, squash=amount * 0.016 * beat, ears=((amount * 9.0 * flop, amount * 6.0 * flop), (amount * 8.0 * flop, amount * 7.0 * flop)))


def _add(pose, more):
    for key, value in more.items():
        if key == "ears":
            pose["ears"] = tuple((a + c, b + d) for (a, b), (c, d) in zip(pose.get("ears", ((0.0, 0.0), (0.0, 0.0))), value))
        else:
            pose[key] = pose.get(key, mf.BASE.get(key, 0.0)) + value
    return pose


def gaze(pose, target, head=0.3, most=4.0, strong=1.0):
    """How he turns his head and eyes to a place in the set: his head does `head` of it, and
    nods down no more than `most` degrees (his chin up, off the glass); his eyes do the rest,
    `strong` times as far as look_at would move them (as far as eyes go: 3). Gives what to add
    to a pose: head_yaw, head_nod and look."""
    seen = moves.look_at(dict(pose, head_yaw=0.0, head_nod=0.0), tuple(target), head=head)
    nod = seen["head_nod"]
    over = max(0.0, nod - most)
    lx, ly = seen["look"]
    ly = max(-2.1, ly - 0.07 * over)
    if strong != 1.0:
        lx, ly = (max(-3.0, min(3.0, v * strong)) for v in (lx, ly))
    return dict(head_yaw=seen["head_yaw"], head_nod=nod - over, look=(lx, ly))


def eyes_to(pose, target, strong=1.0):
    """Where his eyes look, to see a place in the set, with his head as `pose` has it already
    turned (head_yaw, on his twist) and nodded: gives look."""
    seen = moves.look_at(dict(pose, head_yaw=0.0, head_nod=0.0), tuple(target), head=0.0)
    lx = seen["look"][0] - 0.07 * (pose.get("head_yaw", 0.0) + pose.get("twist", 0.0))
    ly = seen["look"][1] + 0.07 * pose.get("head_nod", 0.0)
    return tuple(max(-3.0, min(3.0, v * strong)) for v in (lx, ly))


def act(t):
    sees, sniff, smack, lifts, mouth = CUES["sees"], CUES["sniff"], CUES["smack"], CUES["lifts"], CUES["mouth"]

    # He comes up the last step into the light: from a crouch a stride back from his mark, bent
    # double, his head low behind the table, he straightens and steps up to it.
    up = fx.smooth(t, 0.0, 0.62)
    pose = dict(at=tuple(own(0.0, behind(t), 0.0)), heading=HEADING)
    pose.update(crouch=30.0 * (1.0 - up), bow=12.0 * (1.0 - up), head_nod=12.0 * (1.0 - up))

    # Panting, hard; stopped dead as he sees it; then soft, under his breath, until he lifts it.
    hard = 1.0 - fx.smooth(t, sees - 0.04, 0.12)
    soft = 0.3 * fx.smooth(t, sees + 0.35, 0.3) * (1.0 - fx.smooth(t, lifts - 0.1, 0.15))
    _add(pose, pant(t, hard + soft))

    # He turns to it, at his right hand: his body as he leans in to sniff, and more as he
    # reaches for it; and back towards us as he lifts it, and turned to it, TURNED, at his mouth.
    reach = fx.smooth(t, lifts + 0.05, 0.2)
    lift = fx.smooth(t, lifts + 0.24, 0.22)
    raise_ = fx.smooth(t, lifts + 0.42, 0.33)
    lean = fx.smooth(t, sniff - 0.1, 0.3) * (1.0 - fx.smooth(t, lifts, 0.2))
    pose["twist"] = -(8.0 * fx.smooth(t, sniff - 0.15, 0.35) + 10.0 * reach) * (1.0 - lift) - 10.0 * lift * (1.0 - raise_)

    # Where he looks: down and away while he pants (not up at this low camera, which reads as
    # at us); then at the seed, his eyes first as its glow catches them and his head after; his
    # nose down to it as he sniffs; and following it up as he lifts it. The seed is just under
    # the lens, so a look at it with his eyes alone reads as a look at us: his head does most
    # of it, turned and nodded to it, and his eyes go further than look_at's.
    eyes_on = fx.smooth(t, sees - 0.05, 0.1)
    head_on = fx.smooth(t, sees, 0.3)
    seed = SEED_ON_TABLE + (SEED_RAISED - SEED_ON_TABLE) * lift + (SEED_BITE - SEED_RAISED) * raise_
    # Under his chin it is too near for his head to go down to it: his chin would be on it.
    watch = gaze(pose, seed, head=0.6, most=fx.mix(16.0, 2.0, raise_), strong=1.8)
    nose = gaze(pose, seed, head=0.85, most=20.0, strong=1.8)
    seen = {key: fx.mix(watch[key], nose[key], lean) for key in watch}
    # Its twist turns his head with it: his neck takes it back.
    pose["head_yaw"] = 8.0 * (1.0 - head_on) + (seen["head_yaw"] - pose["twist"]) * head_on
    pose["head_nod"] += seen["head_nod"] * head_on
    pose["look"] = fx.mix((0.7, -0.8), seen["look"], eyes_on)

    # His face: wonder at the seed, then hungry, until his mouth opens over it.
    wide = fx.smooth(t, sees, 0.3)
    pose = moves.face(pose, "wonder", wide * (1.0 - fx.smooth(t, sniff, 0.4)))
    pose = moves.face(pose, "hungry", fx.smooth(t, sniff, 0.4))

    # Stopped dead: a start, eyes wide, pupils huge (the seed's green in them), ears up. His
    # pupils come back to their size as he leans in to it: as big as his eyes, they cannot be
    # seen to point.
    start = mf.kick(t, sees, 7.0)
    pose["head_nod"] -= 4.0 * start
    pose["squash"] = pose.get("squash", 0.0) - 0.03 * start
    pose["pupil"] = 1.05 + 0.22 * wide * (1.0 - fx.smooth(t, sniff - 0.25, 0.4))      # huge, they could not be seen to point down at it
    _add(pose, dict(ears=((-10.0 * wide, -8.0 * wide), (-10.0 * wide, -8.0 * wide))))

    # He leans in to it, his nose down to its glass, and sniffs: three quick sniffs, his nose
    # twitching up and his chest filling with each.
    pose["bow"] += 6.0 * lean
    sniffs = mf.hold(t, sniff, smack - 0.08, 0.06)
    wave = math.sin(2 * math.pi * 5.0 * (t - sniff))
    pose["head_nod"] -= sniffs * 3.0 * max(0.0, wave)
    pose["head_squash"] = 0.03 * sniffs * wave
    pose["breath"] = pose.get("breath", 0.0) + 0.3 * sniffs * max(0.0, wave)

    # A lip smack: his chin comes up off the glass, and his head back round to us a little, so
    # that his mouth clears the capsule; it opens a little and shuts with a snap; his head bobs
    # up with it.
    snap = smack + 0.16
    opens = mf.bump(t, smack - 0.02, 0.18)
    up_ = mf.hold(t, smack - 0.12, snap + 0.1, 0.12)
    pose["head_nod"] -= 7.0 * up_
    pose["head_yaw"] *= 1.0 - 0.5 * up_
    pose["mouth"] = pose.get("mouth", 0.0) + 0.4 * opens
    pose["head_squash"] += 0.05 * mf.kick(t, snap, 14.0)
    pose["head_nod"] -= 3.0 * mf.kick(t, snap, 10.0)

    # The lift: his paws open wide and go out to the capsule, and close on it either side of its
    # glass as he bends and turns to it, his chin up a little so we keep his face; he lifts it
    # clear of the table, and brings it up to his mouth, his body turning to it.
    out = fx.smooth(t, lifts - 0.02, 0.12)
    arms = {}
    for side in ("arm_l", "arm_r"):
        a = mf.mix(mf.mix(mf.REST, OUT[side], out), REACH[side], reach)
        arms[side] = mf.mix(mf.mix(a, LIFTED[side], lift), BITE[side], raise_)
    pose.update(arms)
    pose["bow"] += 10.0 * out + 7.0 * reach - 11.0 * lift - 2.0 * raise_
    pose["head_nod"] -= 6.0 * out * (1.0 - raise_)
    pose["twist"] += TURNED * raise_
    # At his mouth: his head bows into it and turns to it, his eyes fixed on its glass, and his
    # mouth opens wide for a bite, an inch from it. He leans in a hair more, and is still: S06,
    # what he sees, follows on that look.
    near = fx.smooth(t, lifts + 0.45, 0.35)
    pose["head_nod"] = fx.mix(pose["head_nod"], BOWED_IN, near) + 2.0 * fx.smooth(t, mouth + 0.15, 0.45)
    pose["head_yaw"] = fx.mix(pose["head_yaw"], TO_IT, near)
    pose["look"] = fx.mix(pose["look"], eyes_to(pose, GLASS_BITE, strong=EYES_ON), near)
    gape = fx.smooth(t, mouth - 0.02, 0.2)
    pose["mouth"] = max(pose.get("mouth", 0.0), 0.25 * near, GAPE * gape)
    # His upper lids follow his eyes down, as lids do: from below, that is what says they are
    # turned down, and not at us.
    follow = 0.3 * max(0.0, -pose["look"][1]) / 3.0
    tired = 0.4 * (1.0 - wide) * hard
    lid = max(moves.blinks(t, seed=5) * (1.0 - wide), mf.blink(t, 1.02, snap - 0.05), tired, follow * eyes_on)
    (lu, ll), (ru, rl) = pose.get("eyes", ((0.0, 0.0), (0.0, 0.0)))
    pose["eyes"] = ((max(lu, lid), ll), (max(ru, lid), rl))
    # A breath held in as he lifts it, and let out, hungrily, as his mouth opens on it.
    pose["breath"] = pose.get("breath", 0.0) + 0.7 * raise_ * (1.0 - gape) - 0.3 * gape
    return pose


# ---------------------------------------------------------------- the stage

def dress(stage):
    kept = stage.kept["set"]
    lower_table(stage)
    stage.kept["ring"] = cap_ring(stage)
    props.shoot(stage, kept["capsule"])
    # The group portrait of the keepers is the one that tears loose in S07 and goes past the
    # lens: it hangs behind the camera, not on this wall (there is only one of it).
    stage.hide(kept["drawings"][0][0])
    soften(stage, [thing for thing, _ in kept["drawings"][1:]])
    cheat_pane(stage)
    warm(stage)
    for name, material in (("CapsuleThread", stage.thing("LoftJet").active_material), ("CapsuleBreath", kept["mist"])):
        thing = stage.shape(name, np.zeros((3, 3)) + [0.0, 0.0, -60.0], np.array([[0, 1, 2]]), material=material)
        thing.visible_shadow = False


def tick(stage, t):
    capsule = stage.kept["set"]["capsule"]
    lantern(stage, 1.0, swing(t))
    loft.alarm(stage, -1.0)
    loft._air(stage, hue=SLATE)
    light(stage, swung(stage, swing(t)))
    loft.crack(stage, 0.3)
    cracks(stage)
    loft.burst(stage, -1.0)
    loft.iris(stage, 0.0)
    loft.vent(stage, -1.0)
    loft.locker(stage, 0.0)
    loft.helmet(stage, True)
    loft.dust(stage, t)
    loft.capsule(stage, False)
    # On its table, until his paws have it; then in them.
    table = on_table(stage, capsule)
    held = fx.smooth(t, CUES["lifts"] + 0.24, 0.14)
    if held > 0.0:
        raised = fx.smooth(t, CUES["lifts"] + 0.42, 0.33)
        to_mouth(stage, capsule, raised, tip=LIFTED_TIP * fx.smooth(t, CUES["lifts"] + 0.24, 0.22) * (1.0 - raised) + TIP * raised)
        between(stage, capsule, table, held)
    props.frost(stage, capsule, k=1.0)
    props.readout(stage, capsule, k=1.0)
    # It glows up as he sees it (the first green in the film, on his face from below).
    glows = 1.7 + 0.3 * fx.smooth(t, CUES["sees"] - 0.1, 0.5)
    props.glow(stage, capsule, k=glows)
    seed_lamp(stage, capsule, glows)
    thread(stage, t, 1.0)
    breath(stage, t, CUES["mouth"] + 0.05, onto=GLASS_BITE)
    wet(stage, act(t))
