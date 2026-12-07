"""Panting from the climb, he finds the capsule glowing on its table and lifts it to his mouth.

S05. Medium close-up on the loft's "hug" axis (VIEWS["hug"]): Pao behind the capsule's table,
the seed glowing on it low in the foreground, his face in the lantern's gold, and over his right
shoulder (our left), through the broken corner, the cracked pane, still. The camera pushes in
slowly, and goes on pushing through S07, as one set-up: `hug` gives it for both shots.

He comes up into the light bent double and panting from the climb, ears flopping; sees the
seed and stops dead, pupils huge; leans in and sniffs; smacks his lips; lifts the capsule off
its table in both paws and brings it up under his chin, his head tipped back; and opens his
mouth wide over it, his breath rolling over the frosted glass, his eyes half shut in bliss.

The lantern hangs outside the round window, behind the camera, as the set has it: its swing is
seen as its gold sliding over him (the set's key light is swung with it). The capsule stands at
the near edge of its table, not in its middle as the set has it, so that his short arms reach it,
and at his right hand, so that it stands beside his face and not in front of his mouth; and the
table is lower than the set has it, so that the capsule stands below his face, not across it.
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
# edge and he can hold it so low.
UP_AT = (0.0, -0.36, 0.58)
STEP = 0.08
LIFT_AT = (-0.1, -0.39, 0.62)       # on the way up: lifted clear of the (lowered) table first, and below his face

# His arms, found with the model's own reach (mf.reach) for his paws either side of the glass,
# started from the arms the shot had when the capsule stood in front of him. Each is (raised,
# forward, across, bent, rolled); none bends past 26.
REACH = dict(arm_l=(33.51, 61.75, 67.0, 20.0, 0.0), arm_r=(24.44, 70.0, 83.62, 20.0, 0.0))    # on it at the (lowered) table, bowed 17 and turned 18 to it
OUT = dict(arm_l=(20.51, 55.5, 37.94, 20.0, 0.0), arm_r=(1.56, 67.06, 70.0, 20.0, 0.0))       # on the way to it, open wide, bowed 10 and turned 10
LIFT = dict(arm_l=(26.56, 70.19, 67.0, 20.0, 0.0), arm_r=(19.19, 74.81, 71.62, 20.0, 0.0))   # lifting it (LIFT_AT), bowed 6 and turned 10
UP = dict(arm_l=(19.62, 49.37, 67.0, 26.0, 0.0), arm_r=(19.62, 49.37, 67.0, 26.0, 0.0))      # up under his chin (UP_AT), leaning back 2
TIPPED = 15.0                       # how far his head is tipped back as he holds it there, his mouth open (S07 begins so)
GAPE = 0.62                         # how wide his mouth is over it: a bite's, as the model bites (wider, with his head back, it is the model's yawn)
BLISS = 0.55                        # how far his lower lids come up in bliss, his mouth open over it (S07 begins so)
SEED_ON_TABLE = own(TABLE[0], TABLE[1], TOP + props.SEED)
SEED_LIFTED = own(LIFT_AT[0], LIFT_AT[1], LIFT_AT[2] - props.GRIP + props.SEED)
SEED_HELD = own(UP_AT[0], UP_AT[1] + STEP, UP_AT[2] - props.GRIP + props.SEED)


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
CRACKS = 0.35
# His eyes are painted wet (kit.panda: their "shine"), and from this camera they mirrored the
# set's big gold key: it filled an eye, and under a shut lid it read as an open eye (in S07's
# hug, a wink). So here they shine less, GLOSS (the model's is 0.12, its fur 0.85), and not at
# all as his lids shut.
GLOSS = 0.4


def cracks(stage, k=0.0):
    """How brightly the pane's cracks glow: CRACKS at `k` 0, as the set has them at 1."""
    stage.glows(stage.kept["set"]["cracks"], strength=fx.mix(CRACKS, 2.2, k))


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

def breath(stage, t, start, n=16, seed=3):
    """A puff of warm breath out of his open mouth, rolling down over the capsule and thinning:
    soft streaks of the room's mist, from `start` (nothing before it)."""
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
    way = ahead[None, :] * rng.uniform(0.35, 0.55, (n, 1)) + np.array([0.0, 0.0, -0.45]) + rng.normal(0.0, 0.08, (n, 3))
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
    # reaches for it; and back square to us as he brings it up under his chin.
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
    seed = SEED_ON_TABLE + (SEED_LIFTED - SEED_ON_TABLE) * lift + (SEED_HELD - SEED_LIFTED) * raise_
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
    pose = moves.face(pose, "hungry", fx.smooth(t, sniff, 0.4) * (1.0 - fx.smooth(t, mouth, 0.2)))

    # Stopped dead: a start, eyes wide, pupils huge (the seed's green in them), ears up. His
    # pupils come back to their size as he leans in to it: as big as his eyes, they cannot be
    # seen to point.
    start = mf.kick(t, sees, 7.0)
    pose["head_nod"] -= 4.0 * start
    pose["squash"] = pose.get("squash", 0.0) - 0.03 * start
    pose["pupil"] = 1.05 + 0.45 * wide * (1.0 - fx.smooth(t, sniff - 0.25, 0.4))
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
    # clear of the table, and brings it in and up under his chin, leaning back.
    out = fx.smooth(t, lifts - 0.02, 0.12)
    arms = {}
    for side in ("arm_l", "arm_r"):
        a = mf.mix(mf.mix(mf.REST, OUT[side], out), REACH[side], reach)
        arms[side] = mf.mix(mf.mix(a, LIFT[side], lift), UP[side], raise_)
    pose.update(arms)
    pose["bow"] += 10.0 * out + 7.0 * reach - 11.0 * lift - 8.0 * raise_
    pose["head_nod"] -= 6.0 * out * (1.0 - raise_)
    # Under his chin, his head tips back and his mouth comes open, waiting for it to drop in, as
    # the model waits for its food; and it stays tipped back as he opens his mouth over it, so
    # that from this low camera the capsule's ring is seen under his open mouth. (Level, the
    # ring was in his mouth in the picture, and it read as a baby's bottle.)
    back = fx.smooth(t, lifts + 0.3, 0.35)
    settle = fx.smooth(t, mouth + 0.02, 0.3)
    pose["head_nod"] -= 14.0 * back * (1.0 - settle) + TIPPED * settle

    # Mouth open over it, as wide as for a bite, he breathes out; his eyes half shut in bliss,
    # from below, as a smile shuts them (from above, with his head back and his mouth wide, it
    # was a yawn). They rolled up as his head tipped back, and now drift down to the capsule,
    # and stop there.
    gape = fx.smooth(t, mouth - 0.02, 0.2)
    pose["mouth"] = max(pose.get("mouth", 0.0), 0.3 * back, GAPE * gape)
    bliss = fx.smooth(t, mouth - 0.1, 0.35)
    drift = fx.smooth(t, mouth + 0.15, 0.4)
    roll = fx.smooth(t, lifts + 0.35, 0.3) * (1.0 - drift)
    lx, ly = pose["look"]
    pose["look"] = (lx * (1.0 - roll), fx.mix(ly, 1.0, roll))
    # His upper lids follow his eyes down, as lids do: from below, that is what says they are
    # turned down, and not at us.
    follow = 0.3 * max(0.0, -pose["look"][1]) / 3.0
    tired = 0.4 * (1.0 - wide) * hard
    lid = max(moves.blinks(t, seed=5) * (1.0 - wide), mf.blink(t, 1.02, snap - 0.05), tired, 0.1 * bliss, follow * eyes_on * (1.0 - bliss))
    (lu, ll), (ru, rl) = pose.get("eyes", ((0.0, 0.0), (0.0, 0.0)))
    pose["eyes"] = ((max(lu, lid), max(ll, BLISS * bliss)), (max(ru, lid), max(rl, BLISS * bliss)))
    # A breath held in as he lifts it, and let out over the glass.
    pose["breath"] = pose.get("breath", 0.0) + 0.7 * raise_ * (1.0 - bliss) - 0.3 * bliss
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
    for name, material in (("CapsuleThread", stage.thing("LoftJet").active_material), ("CapsuleBreath", kept["mist"])):
        thing = stage.shape(name, np.zeros((3, 3)) + [0.0, 0.0, -60.0], np.array([[0, 1, 2]]), material=material)
        thing.visible_shadow = False


def tick(stage, t):
    capsule = stage.kept["set"]["capsule"]
    lantern(stage, 1.0, swing(t))
    loft.alarm(stage, -1.0)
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
        props.carry(stage, capsule, "up", t)
        between(stage, capsule, table, held)
    props.frost(stage, capsule, k=1.0)
    props.readout(stage, capsule, k=1.0)
    # It glows up as he sees it (the first green in the film, on his face from below).
    props.glow(stage, capsule, k=1.7 + 0.3 * fx.smooth(t, CUES["sees"] - 0.1, 0.5))
    thread(stage, t, 1.0)
    breath(stage, t, CUES["mouth"] + 0.05)
    wet(stage, act(t))
