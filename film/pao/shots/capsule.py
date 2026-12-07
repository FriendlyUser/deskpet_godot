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
the near edge of its table, not in its middle as the set has it, so that his short arms reach it.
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
STILLS = (0.1, 0.5, 0.8, 1.4, 1.95, 2.4, 2.75, 3.1, 3.6)

# ---------------------------------------------------------------- where he is, and the camera

HERE = np.array(loft.PLACES["capsule"]["at"], float)        # behind the capsule's table
HEADING = -60.0                                             # square on to the camera, as VIEWS["hug"] has him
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


def camera(t):
    return hug(t)


# ---------------------------------------------------------------- the capsule on its table

# Where it stands: near the edge of its table nearest him (the table's middle is 0.52 m in
# front of him, past the reach of his short arms), turned as he is, so that its readout faces
# him. His muzzle reaches further forward than his paws do, and the capsule's ring is as high
# as his mouth: so wherever he stands to it, he must keep his chin up to stay off its glass.
TABLE = (0.02, -0.44)
UP_AT = (0.0, -0.37, 0.64)          # the middle of his paws as he holds it up under his chin: its foot 3 cm off the table

# His arms, found with the model's own reach (mf.reach) for his paws at the glass. Each is
# (raised, forward, across, bent, rolled); none bends past 26.
REACH = dict(arm_l=(28.88, 83.94, 79.0, 20.0, 0.0), arm_r=(31.25, 83.5, 75.5, 20.0, 0.0))    # on it at the table, bowed 10
OUT = dict(arm_l=(8.88, 59.0, 57.94, 20.0, 0.0), arm_r=(12.25, 56.38, 54.0, 20.0, 0.0))      # on the way to it, bowed 5
UP = dict(arm_l=(31.06, 61.0, 75.0, 26.0, 0.0), arm_r=(31.06, 61.0, 75.0, 26.0, 0.0))        # up under his chin (UP_AT), leaning back 2
SEED_ON_TABLE = own(TABLE[0], TABLE[1], loft.STAND[2] + props.SEED)
SEED_HELD = own(UP_AT[0], UP_AT[1], UP_AT[2] - props.GRIP + props.SEED)


def on_table(stage, capsule):
    """The capsule standing on its table, as this shot has it; gives its place (4 x 4)."""
    put = props._moved(*own(TABLE[0], TABLE[1], loft.STAND[2])) @ props._turn(0.0, 0.0, HEADING)
    capsule["capsule"].matrix_world = props._matrix(put)
    stage.hide(capsule["capsule"], False)
    return put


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
    way = ahead[None, :] * rng.uniform(0.2, 0.4, (n, 1)) + np.array([0.0, 0.0, -0.3]) + rng.normal(0.0, 0.1, (n, 3))
    slows = (1.0 - np.exp(-2.2 * age)) / 2.2
    # Born just out of his mouth, not in it, and so thin that the glass shows through it.
    at = lips + ahead * 0.04 + way * slows[:, None] + np.array([0.0, 0.0, 0.05]) * age[:, None] ** 2
    size = 0.03 + 0.08 * np.sqrt(age)
    thick = 0.17 * np.clip(age / 0.15, 0.0, 1.0) * np.clip(1.0 - age / 1.2, 0.0, 1.0) ** 1.5
    loft._streaks(stage, "CapsuleBreath", at[alive], size[alive], way[alive], 1.3, thick[alive])


# ---------------------------------------------------------------- his acting

def pant(t, amount):
    """Panting from the climb: quick deep breaths, mouth open, belly heaving, ears flopping
    with each breath. Gives what to add to a pose."""
    if amount <= 0.0:
        return {}
    beat = math.sin(2 * math.pi * 2.7 * t)
    flop = math.sin(2 * math.pi * 2.7 * t - 0.9)
    return dict(breath=amount * (0.6 + 0.6 * beat), plump=amount * 0.03 * beat, mouth=amount * (0.3 + 0.1 * beat),
                head_nod=amount * 2.0 * beat, squash=amount * 0.012 * beat, ears=((amount * 7.0 * flop, amount * 5.0 * flop), (amount * 6.0 * flop, amount * 6.0 * flop)))


def _add(pose, more):
    for key, value in more.items():
        if key == "ears":
            pose["ears"] = tuple((a + c, b + d) for (a, b), (c, d) in zip(pose.get("ears", ((0.0, 0.0), (0.0, 0.0))), value))
        else:
            pose[key] = pose.get(key, mf.BASE.get(key, 0.0)) + value
    return pose


def gaze(pose, target, head=0.3, most=4.0):
    """How he turns his head and eyes to a place in the set: his head does `head` of it, and
    nods down no more than `most` degrees (his chin up, off the glass); his eyes do the rest.
    Gives what to add to a pose: head_yaw, head_nod and look."""
    seen = moves.look_at(dict(pose, head_yaw=0.0, head_nod=0.0), tuple(target), head=head)
    nod = seen["head_nod"]
    over = max(0.0, nod - most)
    lx, ly = seen["look"]
    return dict(head_yaw=seen["head_yaw"], head_nod=nod - over, look=(lx, max(-2.1, ly - 0.07 * over)))


def act(t):
    sees, sniff, smack, lifts, mouth = CUES["sees"], CUES["sniff"], CUES["smack"], CUES["lifts"], CUES["mouth"]

    # He comes up the last step into the light: from a crouch a stride back from his mark, his
    # head low behind the capsule, he straightens and steps up to the table.
    up = fx.smooth(t, 0.0, 0.62)
    step = fx.smooth(t, 0.05, 0.5)
    pose = dict(at=tuple(own(0.0, 0.12 * (1.0 - step), 0.0)), heading=HEADING)
    pose.update(crouch=20.0 * (1.0 - up), bow=7.0 * (1.0 - up), head_nod=9.0 * (1.0 - up))

    # Panting, hard; stopped dead as he sees it; then soft, under his breath, until he lifts it.
    hard = 1.0 - fx.smooth(t, sees - 0.04, 0.12)
    soft = 0.3 * fx.smooth(t, sees + 0.35, 0.3) * (1.0 - fx.smooth(t, lifts - 0.1, 0.15))
    _add(pose, pant(t, hard + soft))

    # Where he looks: down while he pants; then at the seed, his chin up and his eyes down on it,
    # following it as he lifts it.
    at_seed = fx.smooth(t, sees - 0.06, 0.12)
    raise_ = fx.smooth(t, lifts + 0.3, 0.45)
    seed = SEED_ON_TABLE + (SEED_HELD - SEED_ON_TABLE) * raise_
    seen = gaze(pose, seed)
    pose["head_yaw"] = seen["head_yaw"] * at_seed
    pose["head_nod"] += seen["head_nod"] * at_seed
    pose["look"] = (seen["look"][0] * at_seed, -0.6 * (1.0 - at_seed) + seen["look"][1] * at_seed)

    # His face: wonder at the seed, then hungry, until his mouth opens over it.
    wide = fx.smooth(t, sees, 0.3)
    pose = moves.face(pose, "wonder", wide * (1.0 - fx.smooth(t, sniff, 0.4)))
    pose = moves.face(pose, "hungry", fx.smooth(t, sniff, 0.4) * (1.0 - fx.smooth(t, mouth, 0.2)))

    # Stopped dead: a start, eyes wide, pupils huge (the seed's green in them), ears up.
    start = mf.kick(t, sees, 7.0)
    pose["head_nod"] -= 4.0 * start
    pose["squash"] = pose.get("squash", 0.0) - 0.03 * start
    pose["pupil"] = 1.0 + 0.55 * wide - 0.15 * fx.smooth(t, mouth, 0.4)
    _add(pose, dict(ears=((-10.0 * wide, -8.0 * wide), (-10.0 * wide, -8.0 * wide))))

    # He leans in and sniffs, his chin up over it: three quick sniffs, his nose twitching up.
    lean = fx.smooth(t, sniff - 0.1, 0.3) * (1.0 - fx.smooth(t, lifts, 0.2))
    pose["bow"] += 4.0 * lean
    pose["head_nod"] -= 6.0 * lean
    sniffs = mf.hold(t, sniff, smack - 0.08, 0.06)
    pose["head_nod"] -= sniffs * 1.6 * max(0.0, math.sin(2 * math.pi * 5.0 * (t - sniff)))
    pose["head_squash"] = 0.02 * sniffs * math.sin(2 * math.pi * 5.0 * (t - sniff))

    # A lip smack: his chin comes up off the glass, his mouth opens a little and shuts with a
    # snap; his head bobs up with it.
    snap = smack + 0.16
    opens = mf.bump(t, smack - 0.02, 0.18)
    pose["head_nod"] -= 7.0 * mf.hold(t, smack - 0.12, snap + 0.1, 0.12)
    pose["mouth"] = pose.get("mouth", 0.0) + 0.3 * opens
    pose["head_squash"] += 0.05 * mf.kick(t, snap, 14.0)
    pose["head_nod"] -= 3.0 * mf.kick(t, snap, 10.0)

    # The lift: his paws go out to the capsule and close on it, his chin up over it as he bends;
    # he lifts it off the table and brings it up under his chin, leaning back, his head tipped
    # back.
    out = fx.smooth(t, lifts - 0.02, 0.12)
    reach = fx.smooth(t, lifts + 0.05, 0.2)
    arms = {}
    for side in ("arm_l", "arm_r"):
        a = mf.mix(mf.mix(mf.REST, OUT[side], out), REACH[side], reach)
        arms[side] = mf.mix(a, UP[side], raise_)
    pose.update(arms)
    pose["bow"] += 5.0 * out + 5.0 * reach - 12.0 * raise_
    pose["head_nod"] -= 20.0 * out * (1.0 - raise_)
    back = fx.smooth(t, lifts + 0.3, 0.4)
    pose["head_nod"] -= 20.0 * back

    # Mouth wide over it, he breathes out; his eyes half shut in bliss. They rose with his head
    # as it tipped back, and now drift down to the capsule, and stop there.
    gape = fx.smooth(t, mouth - 0.02, 0.2)
    pose["mouth"] = max(pose.get("mouth", 0.0), 0.88 * gape)
    bliss = fx.smooth(t, mouth + 0.05, 0.35)
    tired = 0.4 * (1.0 - wide) * hard
    lid = max(moves.blinks(t, seed=5) * (1.0 - wide), mf.blink(t, 1.02, snap - 0.05), tired, 0.4 * bliss)
    (lu, ll), (ru, rl) = pose.get("eyes", ((0.0, 0.0), (0.0, 0.0)))
    pose["eyes"] = ((max(lu, lid), max(ll, 0.2 * bliss)), (max(ru, lid), max(rl, 0.2 * bliss)))
    drift = fx.smooth(t, mouth + 0.2, 0.45)
    lx, ly = pose["look"]
    pose["look"] = (lx, max(-2.1, ly - 0.07 * 20.0 * back) + 1.2 * back * (1.0 - drift))
    # A breath held in as he lifts it, and let out over the glass.
    pose["breath"] = pose.get("breath", 0.0) + 0.7 * raise_ * (1.0 - bliss) - 0.3 * bliss
    return pose


# ---------------------------------------------------------------- the stage

def dress(stage):
    kept = stage.kept["set"]
    stage.kept["ring"] = cap_ring(stage)
    _shoot(stage, kept["capsule"])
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


# ---------------------------------------------------------------- to go to props.py, once it is final

SHOOT_TIP = 0.195                   # where the shoot leaves the seed's point, how high up the jar
SHOOT_R = 0.0022                    # how thick its stem is (its radius)
NODE = (0.211, 0.0031, 0.0012)      # its bamboo node ring: how high, how far out, and how thick
CURL = (0.0105, 0.0032, 1.3)        # the curl at its top: how wide it starts, how tight it ends, and how many turns


def _tapered(points, r0, r1, around=8):
    """A round tube through some places, `r0` thick at its start and `r1` at its end."""
    corners, tris = props._tube(points, 1.0, around)
    points = np.asarray(points, float)
    r = np.linspace(r0, r1, len(points))
    corners = (points[:, None, :] + (corners.reshape(len(points), around, 3) - points[:, None, :]) * r[:, None, None]).reshape(-1, 3)
    return corners, tris


def _shoot(stage, capsule):
    """The seed has woken a little: a green shoot from its point, a bamboo node ring round its
    stem, and a curl at its top that turns over towards the capsule's +x (three small solids).
    Made once, in a shot's dress; it hangs from the capsule's empty, so it goes where the
    capsule goes. The stem and the curl wear the seed's own skin, so they glow as it does
    (`glow`); the ring is the darker green of its seam, so that it reads as a node."""
    tip = SHOOT_TIP + 0.031
    stem = props._bezier(np.array([0.0, 0.0, SHOOT_TIP]), np.array([-0.0025, 0.0, SHOOT_TIP + 0.011]),
                         np.array([0.0035, 0.0, SHOOT_TIP + 0.021]), np.array([0.0015, 0.0, tip]), 12)
    r0, r1, turns = CURL
    a = np.linspace(0.0, 2 * math.pi * turns, 40)
    r = r0 * (r1 / r0) ** (a / a[-1])
    middle = np.array([0.0015 + r0, 0.0, tip])
    curl = middle + np.stack([-r * np.cos(a), np.zeros_like(a), r * np.sin(a)], axis=1)
    ring = np.array([[NODE[1] * math.cos(b), NODE[1] * math.sin(b), NODE[0]] for b in np.linspace(0, 2 * math.pi, 17)])
    skin, seam = capsule["skin"], props._material(capsule["seed_seam"])
    out = []
    for name, (corners, tris), material in (("seed_shoot_stem", _tapered(stem, SHOOT_R, SHOOT_R * 0.85), skin),
                                            ("seed_shoot_curl", _tapered(curl, SHOOT_R * 0.85, 0.0008), skin),
                                            ("seed_shoot_node", props._tube(ring, NODE[2], 8), seam)):
        thing = stage.shape(name, corners, tris, material=material)
        thing.visible_shadow = False
        out.append(props._hang(thing, capsule["capsule"]))
    return out
