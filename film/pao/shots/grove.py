"""Pao bustles in, snaps a dead stalk off a stump, juggles it and bites it, and it falls to chalk in his paws; he flops down, and a gold light blinks on high in the tree.

S04. A medium shot from three-quarters in front of him and a little below, locked off, in the
grove's clearing: pale stalks and stumps about him, and the trunk of the great tree soft and dark
in the upper left of the picture. He comes in from the right, up the lane from the door, as he
went out of S03 to the left. A broken stalk leans out of a stump in his way; he snaps it off in
passing, turns to us with it, and juggles it.

The juggling is quicker than the Moon allows: thrown that high, the stalk would hang for most of
two seconds, and the cut gives it six frames. So the stalk flies on cartoon time, and nothing
else in the shot does. Between his paws it is where props.grip puts it; in the air it goes from
where his paws let it go to where they catch it, as they are in those frames (see _then).

The standing stalks right behind him in the picture are taken away (_behind_him), so that he
stands against the soft dark of the tree's trunk and the dome, and not against a fence of stalks
as pale as he is; those at the sides, the stumps and the fallen tops stay, and frame him.

The gold point is the loft's lantern (dome.lantern drives it), but where the camera sees it is a
cheat: the lantern is 62 degrees up from here, far out of the picture. Its glow is copied into the
picture, high in the tree over his head, between the stalks; and his look up to it is a look up
and to our left, where S05 has the lantern at the top of its picture.
"""
import math
from pathlib import Path
from types import SimpleNamespace

import numpy as np

from kit import acting, fx, panda
from kit.panda import mf

from .. import moves, props, world
from ..sets import dome

FRAMES = 135
SET = "dome"
CUES = {"takes": 0.250, "catch1": 0.917, "catch2": 1.333, "throw": 1.500, "catch3": 1.750, "bite": 2.250, "rumble": 3.833, "sits": 4.250,
        "blink1": 4.583, "blink2": 4.833, "blink3": 5.000, "looks": 5.000}
STILLS = (0.0, 0.25, 0.917, 1.625, 2.25, 2.75, 3.4, 4.25, 4.583, 5.0, 5.5)


def _at(frame):
    return frame / 24.0


# ---------------------------------------------------------------- the camera

P = (-9.4, -18.9)                           # what the camera looks at, on the clearing's floor
SEEN_FROM = 219.0                           # and where it is from there: a bearing, degrees clockwise from +y (towards the door, a little to the side)
FAR = 4.8
LENS = 35.0
EYE = (P[0] + FAR * math.sin(math.radians(SEEN_FROM)), P[1] + FAR * math.cos(math.radians(SEEN_FROM)))
EYE = (EYE[0], EYE[1], dome.ground(*EYE) + 0.55)            # a little below his eyes: slightly low
LOOK = (P[0], P[1], dome.ground(*P) + 1.15)                  # room over his head for the throw
FOCUS = 4.7                                 # on him: the tree, 26 m off, goes soft
BLUR = 0.6                                  # wide open: the stalks behind him go soft, and he stands out from them

# The push. Wide and locked off for the juggling, which needs the room over his head; then, from
# the last catch, the camera comes in on him (and a little round him, so that the bite is seen
# nearer side on), slowly, for the bite, the crumble and his face, and holds there to the end:
# his face and his paws, the sit and the look up. It goes round him on an arc, about where he
# stands, from where the wide camera is to CLOSE: a bearing from him, how far (on the floor), how
# high over the floor, and the height over his feet that it looks at.
PUSH = (42, 34)                             # from the frame of the last catch (CATCH3), and over so many frames
CLOSE = dict(bearing=230.0, far=2.9, high=0.85, look=0.72)
CLOSE_BLUR = 0.9                            # a little less wide open, close: his paws and his face both sharp


def _pivot():
    """Where he stands for most of the shot (STAND, below), as an array."""
    return np.array(_along(-0.35))


def _polar(eye):
    """Where a camera is from where he stands: bearing, how far on the floor, how high over it."""
    d = np.asarray(eye, float) - _pivot()
    return math.degrees(math.atan2(d[0], d[1])) % 360.0, math.hypot(d[0], d[1]), float(eye[2] - dome.ground(eye[0], eye[1]))


def _pushed(f):
    """How far through the push the camera is at frame f: 0 wide, 1 close; eased in and out."""
    return fx.smooth(f, PUSH[0], PUSH[1])


def _eye_look(k):
    """The camera's place and what it looks at, k of the way from wide (0) to close (1)."""
    b0, r0, h0 = _polar(EYE)
    b1, r1, h1 = CLOSE["bearing"], CLOSE["far"], CLOSE["high"]
    b = b0 + ((b1 - b0 + 180.0) % 360.0 - 180.0) * k
    r = r0 + (r1 - r0) * k
    h = h0 + (h1 - h0) * k
    piv = _pivot()
    x, y = piv[0] + r * math.sin(math.radians(b)), piv[1] + r * math.cos(math.radians(b))
    eye = np.array([x, y, dome.ground(x, y) + h])
    near = np.array([piv[0], piv[1], piv[2] + CLOSE["look"]])
    look = np.asarray(LOOK, float) * (1.0 - k) + near * k
    return eye, look


def camera(t):
    k = _pushed(t * 24.0)
    if k <= 0.0:
        return dict(at=EYE, look=LOOK, lens=LENS, focus=FOCUS, blur=BLUR)
    eye, look = _eye_look(k)
    head = _pivot() + np.array([0.0, 0.0, 0.8])
    focus = float(np.linalg.norm(head - eye)) - 0.1
    return dict(at=tuple(float(v) for v in eye), look=tuple(float(v) for v in look), lens=LENS, focus=FOCUS + (focus - FOCUS) * k, blur=BLUR + (CLOSE_BLUR - BLUR) * k)


def _ray(x, y, far, eye=EYE, look=LOOK):
    """The place `far` metres from a camera (the wide one, unless given) that it sees at x, y in
    its picture (-1 to 1)."""
    eye, look = np.array(eye, float), np.array(look, float)
    ahead = (look - eye) / np.linalg.norm(look - eye)
    side = np.cross(ahead, (0.0, 0.0, 1.0))
    side /= np.linalg.norm(side)
    up = np.cross(side, ahead)
    half = 18.0 / LENS
    way = ahead + x * half * side + y * half * 9.0 / 16.0 * up
    return eye + far * way / np.linalg.norm(way)


# ---------------------------------------------------------------- where he goes

WAY = 325.6                                 # the bearing he comes on, up the lane from the door: to our left
STEP_IN = 1.7 * acting.STEP                 # his steps as he bustles in: longer than his walk's, so that his feet do not blur
IN = 0.6                                    # how far he comes in the shot, fast and slowing
STOPS = 0.58                                # and when he stops
TURNS = (_at(8), _at(8))                    # when he turns to us with it, and how long that takes


def _along(k):
    """k metres along his way through P (minus is before it, where he comes from), on the floor."""
    x, y = P[0] + k * math.sin(math.radians(WAY)), P[1] + k * math.cos(math.radians(WAY))
    return (x, y, dome.ground(x, y))


STAND = _along(-0.35)                       # where he stands for the rest of the shot: a little right of the picture's middle
COMES = 180.0 - WAY                         # the heading he comes on
FACES = -83.6                               # and the heading he turns to: three-quarters to us, looking to our left


def _left(t):
    """How far he has still to go."""
    u = min(1.0, max(0.0, t / STOPS))
    return IN * (1.0 - u) ** 2


# ---------------------------------------------------------------- the stalk, in his paws and in the air

TAKE, REL1, CATCH1, REL2, CATCH2, THROW, CATCH3, BITE = 6, 18, 22, 28, 32, 36, 42, 54
SAT = 102                                   # the frame he lands in his sit, with a bump
THEN = (REL1, CATCH1, REL2, CATCH2, THROW, CATCH3, BITE)    # the frames the flights and the crumble start and end in
HOLD_A = props.ARMS["stalk_hold"]                            # low on our left, up past his shoulder on our right
HOLD_B = dict(arm_l=HOLD_A["arm_r"], arm_r=HOLD_A["arm_l"])  # the same, the other way about
REACH = dict(arm_l=mf.arm(12.0, 78.0, 22.0, 10.0), arm_r=mf.arm(22.0, 80.0, 30.0, 6.0))
FLING = dict(arm_l=mf.arm(62.0, 70.0, 30.0, 4.0), arm_r=mf.arm(62.0, 70.0, 30.0, 4.0))
BITING = props.ARMS["stalk_bite"]
OPEN_PAWS = dict(arm_l=mf.arm(-14.0, 50.0, 30.0, 26.0), arm_r=mf.arm(-14.0, 50.0, 30.0, 26.0))     # held out low, open, the dust running out
DROPPED = dict(arm_l=mf.arm(-16.0, 28.0, 16.0, 18.0), arm_r=mf.arm(-16.0, 28.0, 16.0, 18.0))      # and let fall as the rumble comes
TOSS, HIGH = 0.22, 0.95                     # how high the stalk goes from paw to paw, and when he throws it


def _arms(t):
    """His arms, from the walk's swing to the reach, the holds, the throw, the bite, and his
    open paws."""
    f = t * 24.0
    k = lambda a, n: fx.smooth(f, a, n)
    out = acting.blend(REACH, HOLD_A, k(TAKE, 5))
    out = acting.blend(out, HOLD_B, k(REL1, 3.5))
    out = acting.blend(out, HOLD_A, k(REL2, 3.5))
    out = acting.blend(out, FLING, k(THROW - 1.2, 1.6))
    out = acting.blend(out, HOLD_A, k(THROW + 1.0, 4.0))
    out = acting.blend(out, {key: BITING[key] for key in ("arm_l", "arm_r")}, k(CATCH3 + 1, 9))
    out = acting.blend(out, OPEN_PAWS, k(BITE + 7, 10))
    out = acting.blend(out, DROPPED, k(92, 5))
    out = acting.blend(out, {key: mf.sitting()[key] for key in ("arm_l", "arm_r")}, k(SAT - 5, 6))
    # A flick of the low paw as it tosses, and a give of both as they catch.
    for key in ("arm_l", "arm_r"):
        arm = list(out[key])
        arm[0] += 7.0 * (mf.bump(f, REL1 - 2, 3) + mf.bump(f, REL2 - 2, 3)) - 6.0 * sum(mf.bump(f, c, 4) for c in (CATCH1, CATCH2, CATCH3))
        out[key] = tuple(arm)
    return out


def act(t):
    """Bustling in and snapping the stalk off; juggling it with his eyes shut in a smile; the
    bite, and the chalk; staring at his empty paws; the rumble, the flop, and the look up."""
    f = t * 24.0
    calm = moves.alive(t, seed=5)
    # In, fast and slowing, with long quick steps; both feet down as he stops.
    left = _left(t)
    pose = acting.waddle((2 * STEP_IN * moves.METRE - left) * moves.UNIT, step=STEP_IN, lively=1.4)
    still = dict(pose, rock=calm["rock"], head_tilt=calm["head_tilt"], twist=0.0, bow=0.0, crouch=0.0, plump=0.0, head_nod=0.0)
    pose = acting.blend(pose, still, fx.smooth(t, STOPS - 0.2, 0.25))
    pose["breath"], pose["eyes"] = calm["breath"], calm["eyes"]
    pose["at"] = _along(-0.35 - left)
    # He turns to us with it in two quick steps, his feet coming together.
    turn = fx.smooth(t, *TURNS)
    pose["heading"] = moves.turned(COMES, FACES, turn)
    for key, start in (("foot_l", TURNS[0]), ("foot_r", TURNS[0] + 0.12)):
        foot = list(pose[key])
        lift = mf.bump(t, start, 0.2)
        foot[1] += 12.0 * lift
        foot[2] *= 1.0 - fx.smooth(t, start, 0.2)
        pose[key] = tuple(foot)
    pose.update(_arms(t))
    walking = 1.0 - fx.smooth(t, 0.0, 0.2)
    if walking > 0.0:
        swing = acting.waddle((2 * STEP_IN * moves.METRE - left) * moves.UNIT, step=STEP_IN, lively=1.4)
        pose["arm_l"], pose["arm_r"] = (acting.blend(dict(arm_l=pose["arm_l"], arm_r=pose["arm_r"]), swing, walking)[key] for key in ("arm_l", "arm_r"))

    # The snap as it comes free: a tug down and back.
    tug = mf.bump(f, TAKE - 1, 4)
    pose["crouch"] += 4.0 * tug
    pose["bow"] -= 3.0 * tug
    # The juggling: a bob at each catch, his head going with the stalk; up for the throw.
    for c in (CATCH1, CATCH2, CATCH3):
        pose["crouch"] += 4.0 * mf.bump(f, c - 0.5, 4)
    pose["crouch"] += 6.0 * mf.bump(f, THROW - 4, 4)                       # down, and up he throws it
    side = fx.smooth(f, REL1, 4) - fx.smooth(f, REL2, 4)                    # which way the stalk leans: 0 one way, 1 the other
    juggling = fx.smooth(f, 12, 4) * (1.0 - fx.smooth(f, CATCH3 + 2, 6))
    pose["head_tilt"] += juggling * (5.0 - 10.0 * side)
    pose["head_nod"] += juggling * (4.0 - 20.0 * mf.bump(f, THROW, CATCH3 - THROW + 2))
    pose["rock"] += juggling * 2.5 * math.sin(2 * math.pi * (f - 12) / 20.0)

    # His face: eager as he comes; eyes shut from below in a happy smile as he juggles and
    # brings it to his mouth; the mouth opens wide, and the bite.
    pose = moves.face(pose, "hungry", 1.0 - fx.smooth(f, 10, 4))
    happy = fx.smooth(f, 13, 3) * (1.0 - fx.smooth(f, BITE + 1, 2))
    pose = moves.face(pose, "happy", happy)
    # Shut right up from below, and a little from above: at this size a sliver of eye left open
    # reads as an eye open, not as a smile.
    pose["eyes"] = acting.blend(dict(eyes=pose["eyes"]), dict(eyes=mf.lids(0.15, 1.0)), happy)["eyes"]
    down = fx.smooth(f, BITE + 8, 12)                                       # after the bite, his head comes back to his paws
    bitten = fx.smooth(f, CATCH3 + 1, 9) * (1.0 - down)
    pose["head_yaw"] = pose.get("head_yaw", 0.0) + BITING["head_yaw"] * bitten
    pose["head_nod"] += BITING["head_nod"] * bitten
    wide = fx.smooth(f, CATCH3 + 2, 6) * (1.0 - fx.smooth(f, BITE - 1.5, 1.5))
    pose["mouth"] = max(pose.get("mouth", 0.0), BITING["mouth"] * bitten + 0.35 * wide)
    # Wide open, his head goes back a little, over the stalk (see UNDER); in the chomp it comes
    # down on it.
    pose["head_nod"] += -6.0 * fx.smooth(f, CATCH3 + 3, 5) * (1.0 - fx.smooth(f, *CHOMP)) + 3.0 * mf.bump(f, BITE - 1.0, 4.0)
    if f >= BITE - 1.5:
        chomp = fx.smooth(f, BITE - 1.5, 1.5)
        pose["mouth"] = pose["mouth"] * (1.0 - chomp) + 0.12 * chomp

    # It crumbles: his eyes pop open, pupils tiny; a jerk back; then down to his paws.
    popped = fx.smooth(f, BITE + 1, 2) * (1.0 - fx.smooth(f, 66, 14))
    pose["eyes"] = acting.blend(dict(eyes=pose["eyes"]), dict(eyes=mf.OPEN), fx.smooth(f, BITE + 1, 2) * (1.0 - fx.smooth(f, 64, 6)))["eyes"]
    pose["pupil"] = pose.get("pupil", 1.0) * (1.0 - 0.42 * popped)
    pose["head_nod"] -= 9.0 * mf.bump(f, BITE, 8)
    pose["crouch"] += 3.0 * mf.bump(f, BITE, 8)
    pose["head_nod"] += 10.0 * down * (1.0 - fx.smooth(f, 108, 4))
    pose["look"] = fx.mix(pose.get("look", (0.0, 0.0)), (0.0, -1.6), down * (1.0 - fx.smooth(f, 108, 3)))
    pose["mouth"] = pose["mouth"] * (1.0 - fx.smooth(f, BITE + 4, 8)) + 0.06 * fx.smooth(f, BITE + 4, 8) * (1.0 - fx.smooth(f, 108, 4))
    # Staring at his paws as the last of it runs out; his ears sink flat.
    pose = moves.face(pose, "sad", fx.smooth(f, 72, 16) * (1.0 - fx.smooth(f, 110, 8)))
    # The rumble: his belly quivers, and he does not pat it; his shoulders drop.
    rumble = f - CUES["rumble"] * 24.0
    if rumble >= 0:
        shake = math.exp(-0.35 * rumble) * math.sin(2 * math.pi * rumble / 2.6)
        pose["plump"] = pose.get("plump", 0.0) + 0.035 * shake
        pose["squash"] = pose.get("squash", 0.0) + 0.012 * shake
    dropped = fx.smooth(f, 92, 5)
    pose["bow"] += 5.0 * dropped * (1.0 - fx.smooth(f, SAT, 4))
    pose["crouch"] += 2.5 * dropped

    # The flop into a sit: he gives way, faster and faster, lands with a bump as the cue has
    # it, and settles.
    u = min(1.0, max(0.0, (f - (SAT - 5.0)) / 5.0))
    sit = dict(mf.sitting(), yaw=0.0)
    pose = acting.blend(pose, dict(pose, **{key: sit[key] for key in ("crouch", "plump", "foot_l", "foot_r", "yaw")}), u * u)
    pose["squash"] = pose.get("squash", 0.0) + 0.06 * mf.settle(t, _at(SAT), 3.0, 7.0)
    pose["head_nod"] += 4.0 * mf.settle(t, _at(SAT) + 0.04, 2.5, 6.0)

    # The gold light: his eyes go to it on the first blink; his ears lift; his head turns a
    # little to it and tips up, and then up again: it is high over him, and to our left.
    pose["look"] = fx.mix(pose["look"], (-0.8, 1.6), fx.smooth(f, CUES["blink1"] * 24.0 - 1.0, 2.0))
    pose = moves.face(pose, "wonder", fx.smooth(f, 112, 7))
    looks = CUES["looks"] * 24.0
    turned_ = fx.smooth(f, looks - 1.0, 6.0)
    pose["head_yaw"] += -14.0 * turned_
    pose["head_nod"] += -14.0 * turned_ - 16.0 * fx.smooth(f, looks + 6.0, 7.0) + 1.5 * mf.settle(t, _at(looks + 13.0), 2.0, 5.0)
    pose["look"] = fx.mix(pose["look"], (-0.5, 2.2), fx.smooth(f, looks + 6.0, 7.0))
    return pose


# ---------------------------------------------------------------- the stalk, frame by frame

class _Then:
    """Pao as he is in another frame (or this one), as much of him as props._held asks for: his
    sockets and where he stands. `swapped` gives each paw for the other, for the stalk held the
    other way about (HOLD_B)."""
    def __init__(self, take, place, swapped=False):
        from mathutils import Matrix
        self.take, self.swapped = take, swapped
        self.pao = SimpleNamespace(matrix_world=Matrix(np.asarray(place, float).tolist()))

    def socket(self, name):
        from kit.stage import Stage
        if self.swapped:
            name = {"palm_l": "palm_r", "palm_r": "palm_l"}.get(name, name)
        return Stage.socket(self, name)


def _then(stage):
    """Pao in the frames that the stalk's flights start and end in, and the bite's: baked now
    if the shot's own baking left them out (as it does for stills)."""
    shot = stage.shot
    frames = acting.bake(shot.poses(), stage.film.build / "meshes", cell=shot.cell or panda.CELL, only=THEN)
    return {i: (acting.load(Path(frames[i]["folder"]) / frames[i]["mesh"]), acting.placed(frames[i])) for i in THEN}


def _held(stage, frame=None, swapped=False):
    """Where the stalk is in his paws: in this frame, or in one of THEN."""
    if frame is None:
        return props._held(_Then(stage.take, props._np(stage.pao.matrix_world), swapped))
    return props._held(_Then(*stage.kept["then"][frame], swapped))


# As it comes up to his mouth, the stalk is held lower under it than props.grip holds it (props.BITE
# has its middle 0.075 m under his lips, so that his mouth closes on top of it): seen from in front,
# a stalk as thick as this one, held there, covers his open mouth, and the bite is not seen. So his
# mouth opens wide over it, and only in the chomp does it come up into his mouth, as his head comes
# down on it; by the bite it is where props has it, and where it crumbles from (kept["broke"]).
UNDER = (0.17, props.BITE[1])               # how far under his lips its middle is while his mouth is open, and as he bites
CHOMP = (BITE - 3.0, 3.0)                   # the chomp: from when, and over how many frames


def _under(f):
    return UNDER[0] + (UNDER[1] - UNDER[0]) * fx.smooth(f, *CHOMP)


def _hold(then, under):
    """props._held, but with the middle of the stalk `under` metres under his lips (and
    props.BITE[0] in front of them) when he bites it."""
    a = props._np(then.socket("palm_l"))[:3, 3]
    b = props._np(then.socket("palm_r"))[:3, 3]
    head = props._np(then.socket("head"))
    bite = props._np(then.socket("lips"))[:3, 3] - head[:3, 1] * props.BITE[0] - head[:3, 2] * under
    up = props._unit(b - a)
    off = bite - a
    near = float(np.linalg.norm(off - (off @ up) * up))
    biting = 1.0 - fx.smooth(near, 0.04, 0.06)
    guide = b + (bite - b) * biting
    up = props._unit(guide - a)
    foot = guide + up * (props.OVER - props.STALK)
    floor = float(props._np(then.socket("ground"))[2, 3])
    lift = floor + 0.1 - foot[2]
    if lift > 0.0 and up[2] > 0.1:
        foot = foot + up * (lift / up[2])
    across = props._unit(np.cross(props._np(then.pao.matrix_world)[:3, 1], up))
    place = np.eye(4)
    place[:3, 0], place[:3, 1], place[:3, 2], place[:3, 3] = across, np.cross(up, across), up, foot
    return dict(at=place, floor=floor, paws=(float((a - foot) @ up), float((b - foot) @ up)),
                mouth=float((bite - foot) @ up) if biting > 0.5 else None)


def _flight(a, b, u, high=0.0, spin=0.0, axis=(0.0, 0.0, 1.0)):
    """The stalk in the air, u of the way (0 to 1) from where it left his paws (a 4 x 4) to where
    they catch it: its middle on an arc `high` over the straight way, turning from the one way
    to the other, and `spin` more (radians) about `axis`."""
    from mathutils import Matrix, Quaternion
    half = props.STALK / 2
    c = (a[:3, 3] + a[:3, 2] * half) * (1.0 - u) + (b[:3, 3] + b[:3, 2] * half) * u
    c[2] += high * 4.0 * u * (1.0 - u)
    q = Matrix(a[:3, :3].tolist()).to_quaternion().slerp(Matrix(b[:3, :3].tolist()).to_quaternion(), u)
    if spin:
        q = Quaternion(axis, spin * u) @ q
    out = np.eye(4)
    out[:3, :3] = np.array(q.to_matrix())
    out[:3, 3] = c - out[:3, 2] * half
    return out


def _put(stage, at, hold=None, t=0.0):
    """The stalk whole at a place (its foot, up it is z); a little chalk sifting from his paws
    if it is in them."""
    s = stage.kept["stalk"]
    s["stalk"].matrix_world = props._matrix(at)
    for piece, rest in zip(s["pieces"], s["rest"]):
        piece.matrix_basis = props._matrix(rest)
    stage.hide(s["stalk"], False)
    for key in ("stalk_dust", "stalk_haze", "stalk_chips"):
        stage.hide(s[key], True)
    if hold is not None:
        props._sift(stage, hold, t)
    stage.hide(s["stalk_sift"], hold is None)


def _stalk(stage, t):
    f = t * 24.0
    s = stage.kept["stalk"]
    if f < TAKE:
        _put(stage, stage.kept["on_stump"])
    elif f < TAKE + 4:
        # Snapped off: it comes from the stump into his paws.
        hold = _held(stage)
        k = fx.smooth(f, TAKE, 4)
        _put(stage, _flight(stage.kept["on_stump"], hold["at"], k))
    elif f <= REL1 or CATCH2 <= f <= THROW:
        hold = _held(stage)
        _put(stage, hold["at"], hold, t)
    elif CATCH1 <= f <= REL2:
        hold = _held(stage, swapped=True)
        _put(stage, hold["at"], hold, t)
    elif f < CATCH1:
        u = (f - REL1) / (CATCH1 - REL1)
        _put(stage, _flight(_held(stage, REL1)["at"], _held(stage, CATCH1, True)["at"], u, TOSS))
    elif f < CATCH2:
        u = (f - REL2) / (CATCH2 - REL2)
        _put(stage, _flight(_held(stage, REL2, True)["at"], _held(stage, CATCH2)["at"], u, TOSS))
    elif f < CATCH3:
        u = (f - THROW) / (CATCH3 - THROW)
        facing = math.radians(FACES)
        _put(stage, _flight(_held(stage, THROW)["at"], _held(stage, CATCH3)["at"], u, HIGH, 2 * math.pi, (math.sin(facing), -math.cos(facing), 0.0)))
    elif f < BITE:
        hold = _hold(_Then(stage.take, props._np(stage.pao.matrix_world)), _under(f))
        _put(stage, hold["at"], hold, t)
    else:
        props.crumble(stage, s, t - CUES["bite"], held=stage.kept["broke"])


# ---------------------------------------------------------------- what the shot adds

BEHIND = (-0.3, 0.42, 11.0)                 # the stalks hidden behind him: from and to, across the picture (-1 to 1), and how far off
STUMP = 0.42                                # how tall the stump is that the stalk is broken from
LEANS = 22.0                                # and how far the stalk leans out of it, towards his way: broken, and hanging by its splinters
CLOSE_EYE, CLOSE_LOOK = _eye_look(1.0)       # the camera once it has come in (from frame PUSH[0] + PUSH[1] to the end)
GOLD_AT = (-0.3, 0.74)                      # where the gold point is seen in that camera's picture: high in the tree behind him, up and to our left of his head
GOLD = _ray(GOLD_AT[0], GOLD_AT[1], 23.0, CLOSE_EYE, CLOSE_LOOK)
GOLD_SIZE = 0.032                           # how big its glow is, as a part of the picture's width: soft, but big enough to read on a phone
KEY = 220.0                                 # the lantern's light on his face, in watts: enough to read as gold on his white, and not as a stain
MOTES = 260
PUFF = 220                                  # the dust he raises as he sits
SITS = _at(SAT)                             # when he lands


def _gold(t):
    """How bright the gold point is: off until the first blink; two blinks; then on, and
    flickering a little, as a flame does."""
    f = t * 24.0
    b1, b2, b3 = (CUES[k] * 24.0 for k in ("blink1", "blink2", "blink3"))
    # Each blink is on in the frame of its cue and dies over the next two or three, as a flame
    # that has not caught. The second is shorter, so that it is dark again before the third.
    blink = lambda b, dies: fx.smooth(f, b - 0.5, 0.5) * (1.0 - fx.smooth(f, b + 0.5, dies))
    k = max(blink(b1, 2.5), 0.8 * blink(b2, 1.8), fx.smooth(f, b3 - 0.5, 0.5))
    return k * fx.flicker(t, seed=4, rate=5.0, depth=0.25) if k > 0.0 else 0.0


def _stump_place():
    """The stump in his way, a little ahead of where he takes the stalk and to his right; and
    the stalk on it, leaning out towards him."""
    at6 = _along(-0.35 - _left(_at(TAKE)))
    a = math.radians(WAY)
    ahead, right = np.array([math.sin(a), math.cos(a), 0.0]), np.array([math.cos(a), -math.sin(a), 0.0])
    foot = np.array(at6) + 0.42 * ahead + 0.3 * right
    foot[2] = dome.ground(foot[0], foot[1])
    lean = math.radians(LEANS)
    up = np.cos(lean) * np.array([0.0, 0.0, 1.0]) - np.sin(lean) * right       # leaning out over his way
    across = np.cross(up, ahead)
    across /= np.linalg.norm(across)
    place = np.eye(4)
    place[:3, 0], place[:3, 1], place[:3, 2] = across, np.cross(up, across), up
    place[:3, 3] = foot + np.array([0.0, 0.0, STUMP - 0.03])
    return foot, place


def _motes_material(stage, name, hue):
    """Dust that only ever adds light: lit, a mote shines; in shadow it is not there."""
    import bpy
    from kit.stage import colour
    m = bpy.data.materials.new(name)
    tree = m.node_tree
    tree.nodes.clear()
    new, link = tree.nodes.new, tree.links.new
    out = new("ShaderNodeOutputMaterial")
    through = new("ShaderNodeBsdfTranslucent")
    through.inputs["Color"].default_value = colour(hue)
    face = new("ShaderNodeBsdfDiffuse")
    face.inputs["Color"].default_value = colour(hue)
    lit = new("ShaderNodeAddShader")
    link(through.outputs["BSDF"], lit.inputs[0])
    link(face.outputs["BSDF"], lit.inputs[1])
    both = new("ShaderNodeAddShader")
    link(new("ShaderNodeBsdfTransparent").outputs["BSDF"], both.inputs[0])
    link(lit.outputs["Shader"], both.inputs[1])
    link(both.outputs["Shader"], out.inputs["Surface"])
    return m


def _behind_him(stage):
    """Hides the standing stalks that the camera sees right behind him, from the clearing's edge
    back to BEHIND's distance, so that he stands out against the dark between the stalks further
    off, and not against a fence of pale ones as pale as he is. Stumps and fallen tops stay."""
    grove = stage.kept["set"]["grove"]
    short = (grove["grove_stump"].data, grove["grove_top"].data)
    eye = np.array(EYE)
    ahead = (np.array(LOOK) - eye) / np.linalg.norm(np.array(LOOK) - eye)
    side = np.cross(ahead, (0.0, 0.0, 1.0))
    side /= np.linalg.norm(side)
    half = 18.0 / LENS
    for thing in stage.kept["set"]["stalks"]:
        if thing.data in short:
            continue
        to = np.array(thing.matrix_world.translation) - eye
        far = float(to @ ahead)
        across = float(to @ side) / far / half if far > 0.1 else 9.0
        if FAR < far < BEHIND[2] and BEHIND[0] < across < BEHIND[1]:
            stage.hide(thing)


def dress(stage):
    kept = stage.kept
    grove = kept["set"]["grove"]
    # Two stalks between the camera and him, out of the picture; and those right behind him.
    for i in (42, 111):
        stage.hide(kept["set"]["stalks"][i])
    _behind_him(stage)
    # The stump, and the stalk broken from it.
    foot, kept["on_stump"] = _stump_place()
    stump = stage.copy(grove["grove_stump"], at=tuple(foot), turn=(0.0, 0.0, 40.0), size=(1.25, 1.25, STUMP / 2.25), name="grove_his_stump")
    stage.hide(stump, False)
    kept["stalk"] = props.stalk(stage)
    kept["then"] = _then(stage)
    kept["broke"] = _held(stage, BITE)
    # The gold point: the lantern's glow, copied to where the camera can see it.
    kept["gold"] = stage.copy(kept["set"]["halo"], at=tuple(GOLD), name="grove_gold")
    far = float(np.linalg.norm(GOLD - CLOSE_EYE))
    stage.place(kept["gold"], size=GOLD_SIZE * far * 36.0 / LENS)
    # Its light on his face: warm, from high up on our left, the side the gold point is on, and
    # level with him (neither behind him nor in front), so that it lights the face he turns to it.
    # It falls steeply, and on his head and shoulders more than on the rest of him, so that the
    # cold light still shapes him below, and the gold reads as a light from above, not a wash.
    head = np.array(STAND) + np.array([0.0, 0.0, 1.05])
    a = math.radians(305.0)
    kept["key"] = stage.spot(at=tuple(head + 1.3 * np.array([math.sin(a), math.cos(a), 0.0]) + np.array([0.0, 0.0, 3.6])), look=tuple(head),
                             strength=0.0, colour=world.GOLD, cone=20.0, edge=0.8, size=0.25, name="GroveKey")
    kept["dust"] = _motes_material(stage, "grove_dust", "#b4b0a6")
    kept["puff"] = props._chalky(stage.paint("grove_puff", world.ASH, rough=1.0), world.ASH, see=0.35, soft=True)
    kept["puffs"] = fx.burst(PUFF, 9, (STAND[0], STAND[1], STAND[2] + 0.06), speed=0.7, up=0.12, spread=(0.22, 0.22, 0.02),
                             size=(0.015, 0.045), life=(2.5, 3.5))


def tick(stage, t):
    kept = stage.kept
    gold = _gold(t)
    dome.lantern(stage, gold)               # 0 until the first blink: no gold before it
    stage.lit(kept["key"], KEY * gold)
    _stalk(stage, t)
    # Dust hanging in the air of the clearing.
    low = (STAND[0] - 2.2, STAND[1] - 2.2, STAND[2] + 0.1)
    high = (STAND[0] + 2.2, STAND[1] + 2.2, STAND[2] + 2.8)
    places, sizes = fx.hang(MOTES, 21, low, high, t, speed=0.025, size=(0.003, 0.008))
    stage.motes("grove_motes", places, sizes, material=kept["dust"])
    # The puff as he sits.
    places, there = fx.fly(kept["puffs"], t - SITS, pull=fx.MOON, air=2.5, floor=STAND[2] + 0.01)
    if t >= SITS and there.any():
        sizes = fx.fade(kept["puffs"], t - SITS, 0.5)[there] * (1.0 + 1.5 * min(1.0, (t - SITS) / 1.5))
        props._motes(stage, "grove_puff", places[there], sizes, material=kept["puff"], round_=True)
    else:
        props._motes(stage, "grove_puff", np.zeros((1, 3)) + [0.0, 0.0, -60.0], 0.001, material=kept["puff"], round_=True)
