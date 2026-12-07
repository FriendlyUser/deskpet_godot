"""Pao bustles in, snaps a dead stalk off a stump, juggles it and bites it, and it falls to stone ash in his paws; he flops down, and a gold light blinks on high in the tree.

S04. A medium shot from three-quarters in front of him and a little below, in the grove's
clearing: stalks and stumps about him, and the trunk of the great tree soft and dark in the upper
left of the picture. He comes in from the right, up the lane from the door, as he went out of S03
to the left. A broken stalk leans out of a stump in his way; he snaps it off in passing, turns to
us with it, and juggles it. The camera holds wide for that (the throw needs the room over his
head); from the last catch it comes in on him (PUSH, CLOSE), for the bite, the crumble and his
face, and holds close to the end.

The juggling is quicker than the Moon allows: thrown that high, the stalk would hang for most of
two seconds, and the cut gives it six frames. So the stalk flies on cartoon time, and nothing
else in the shot does. Between his paws it is where props.grip puts it; in the air it goes from
where his paws let it go to where they catch it, as they are in those frames (see _then). For the
bite he holds it low under his open mouth, so that the open mouth is seen over it, savours it, and
chomps down on it (UNDER, CHOMP); it gives way to dry stone ash, grey and heavy, which runs out of
his paws (_crumble).

The standing stalks right behind him in the picture are taken away (_behind_him), so that he
stands against the soft dark of the tree's trunk and the dome, and not against a fence of stalks
as pale as he is; those at the sides, the stumps and the fallen tops stay, and frame him, and the
nearest the lens are in shadow (_in_shadow).

The gold point is the loft's lantern (dome.lantern drives it), but where the camera sees it is a
cheat: the lantern is 62 degrees up from here, far out of the picture. Its glow is copied into the
picture, high in the tree over his head, in front of the trunk; and his look up to it is a look up
and to our left, where S05 has the lantern at the top of its picture. Its light on him (KEY) is a
cheat too, a bright soft gold on his face from where he looks; and it glints in his eyes (CATCH).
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
CUES = {"takes": 0.250, "catch1": 0.917, "catch2": 1.333, "throw": 1.500, "catch3": 1.750, "bite": 2.500, "rumble": 3.833, "sits": 4.250,
        "blink1": 4.583, "blink2": 4.833, "blink3": 5.000, "looks": 5.000}
STILLS = (0.0, 0.25, 0.917, 1.625, 2.375, 2.625, 3.0, 3.6, 4.25, 4.583, 5.0, 5.5)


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
PUSH = (42, 30)                             # from the frame of the last catch (CATCH3), and over so many frames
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

# The frames: he takes it; tosses it from paw to paw and back (six frames in the air each way, so
# that a toss reads as a toss and does not strobe), throws it high and catches it; and the bite,
# with the time before it for his mouth to open wide over it and savour it (see act).
TAKE, REL1, CATCH1, REL2, CATCH2, THROW, CATCH3, BITE = 6, 16, 22, 26, 32, 36, 42, 60
SAT = 102                                   # the frame he lands in his sit, with a bump
POURS = tuple(range(BITE + 4, BITE + 44, 6))                 # frames his paws are known in (as they open), for the ash that runs out of them
THEN = (REL1, CATCH1, REL2, CATCH2, THROW, CATCH3, BITE) + POURS    # the frames the flights and the crumble start and end in, and those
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
    bite, and the ash; staring at his empty paws; the rumble, the flop, and the look up."""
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
    # The mouth opens wide over the stalk (see UNDER), and wider; his head goes back, and on
    # back, as he savours it: then the chomp, his head coming down on it.
    relish = fx.smooth(f, CATCH3 + 8, CHOMP[0] - CATCH3 - 8)
    wide = (0.27 * fx.smooth(f, CATCH3 + 2, 6) + 0.1 * relish) * (1.0 - fx.smooth(f, BITE - 1.5, 1.5))
    pose["mouth"] = max(pose.get("mouth", 0.0), BITING["mouth"] * bitten + wide)
    pose["head_nod"] += -(4.0 * fx.smooth(f, CATCH3 + 3, 5) + 5.0 * relish) * (1.0 - fx.smooth(f, *CHOMP)) + 3.0 * mf.bump(f, BITE - 1.0, 4.0)
    if f >= BITE - 1.5:
        chomp = fx.smooth(f, BITE - 1.5, 1.5)
        pose["mouth"] = pose["mouth"] * (1.0 - chomp) + 0.12 * chomp

    # It crumbles: his eyes pop open, pupils tiny; a jerk back; then down to his paws.
    popped = fx.smooth(f, BITE + 1, 2) * (1.0 - fx.smooth(f, BITE + 12, 14))
    pose["eyes"] = acting.blend(dict(eyes=pose["eyes"]), dict(eyes=mf.OPEN), fx.smooth(f, BITE + 1, 2) * (1.0 - fx.smooth(f, BITE + 10, 6)))["eyes"]
    pose["pupil"] = pose.get("pupil", 1.0) * (1.0 - 0.42 * popped)
    pose["head_nod"] -= 9.0 * mf.bump(f, BITE, 8)
    pose["crouch"] += 3.0 * mf.bump(f, BITE, 8)
    pose["head_nod"] += 10.0 * down * (1.0 - fx.smooth(f, 108, 4))
    pose["look"] = fx.mix(pose.get("look", (0.0, 0.0)), (0.0, -1.6), down * (1.0 - fx.smooth(f, 108, 3)))
    pose["mouth"] = pose["mouth"] * (1.0 - fx.smooth(f, BITE + 4, 8)) + 0.06 * fx.smooth(f, BITE + 4, 8) * (1.0 - fx.smooth(f, 108, 4))
    # Staring at his paws as the last of it runs out; his ears sink flat.
    pose = moves.face(pose, "sad", fx.smooth(f, BITE + 18, 12) * (1.0 - fx.smooth(f, 110, 8)))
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
        _crumble(stage, s, t - CUES["bite"], stage.kept["broke"])


# ---------------------------------------------------------------- the crumble: stone ash

# What it falls to is dry stone ash: grey, darker than his white chest and paler than his black,
# and heavy, so that it pours and falls rather than sprays (props.crumble's chalk is white and
# flies out in a burst, and against his white belly it read as a splash of water). The shapes of
# the crumble are props.crumble's (the bitten piece gone, the rest coming away from his paws
# outwards, falling, and shattering on the ground), with less and slower dust; and ash runs out of
# his paws as he holds them open, thinning, for POUR seconds.
ASH = "#5c5d61"                             # the ash: a cold, dark stone grey
ASH_HAZE = "#6c6d71"                        # its finest, that hangs a moment at his mouth
ASH_CHIPS = "#8c8c88"                       # chips of the stalk's shell: nearer its own bone
POWDER = ((0.012, 0.03), 2.0)               # the ash's motes: how big (metres across), and how thick the air is for them (fx.fly): heavy
CRUMBS = ((0.003, 0.007), 1.2)              # and its crumbs
POUR = 1.5                                  # how long ash runs out of his paws after the bite, thinning to nothing


def _puff(n, seed, at, speed, up, spread, born, within=0.1, fine=0.75):
    """A puff of ash (fx.burst) thrown at `born` seconds, that lasts: `fine` of it powder and the
    rest crumbs, as props._puff makes, but heavier. Gives the powder and the crumbs, each a list
    of (puff, air) for props._settle."""
    at = np.asarray(at, float)
    out = []
    for k, (part, (size, air)) in enumerate(((fine, POWDER), (1.0 - fine, CRUMBS))):
        m = max(1, int(round(n * part)))
        where = at if at.ndim == 1 else (at[:m] if k == 0 else at[-m:])
        puff = fx.burst(m, seed + 1000 * k, where, speed=speed, up=up, spread=spread, size=size, life=(1e6, 1e6), within=within)
        puff["born"] = puff["born"] + born
        puff["throw"][:, 2] = np.minimum(puff["throw"][:, 2], 0.15)            # it slumps, and falls: it is not blown up
        small = np.random.default_rng(seed + 1000 * k + 500).uniform(0.0, 1.0, m)
        puff["size"] = size[0] + (size[1] - size[0]) * small * small
        out.append([(puff, air)])
    return out


def _palms(stage):
    """Where his palms are in BITE and each of POURS (baked in THEN): for _paws."""
    return np.array([[props._np(_Then(*stage.kept["then"][i]).socket(name))[:3, 3] for name in ("palm_l", "palm_r")] for i in (BITE,) + POURS])


def _paws(stage, f):
    """Where his paws are at frame f (between BITE and the last of POURS): the middles of his
    palms, between the frames either side that are known (kept["palms"])."""
    known = np.array((BITE,) + POURS, float)
    return [np.interp(f, known, stage.kept["palms"][:, k, axis]) for k in (0, 1) for axis in (0, 1, 2)]


def _pour(stage, n=320, seed=70):
    """Ash running out of his paws: each mote let go from under one paw, where that paw is when
    it goes, more at first and fewer as it runs out, falling. Gives a list of (puff, air)."""
    rng = np.random.default_rng(seed)
    born = POUR * rng.uniform(0.0, 1.0, n) ** 1.8
    which = rng.integers(0, 2, n)
    paws = np.array([_paws(stage, BITE + 24.0 * b) for b in born]).reshape(n, 2, 3)
    at = paws[np.arange(n), which]
    at += rng.normal(0.0, 1.0, (n, 3)) * (0.025, 0.025, 0.01) - (0.0, 0.0, 0.05)
    throw = rng.normal(0.0, 0.05, (n, 3))
    throw[:, 2] = -rng.uniform(0.05, 0.3, n)
    small = rng.uniform(0.0, 1.0, n)
    size = POWDER[0][0] + (POWDER[0][1] - POWDER[0][0]) * small * small
    return [(dict(start=at, throw=throw, born=born, life=np.full(n, 1e6), size=size, spin=rng.uniform(-360, 360, n),
                  turn=rng.uniform(0, 360, n)), 1.4)]


def _crumble(stage, s, t, hold):
    """props.crumble, in stone ash (see ASH): `t` seconds after the bite, from `hold`, where his
    paws and his mouth had the stalk as it gave way."""
    place, floor = hold["at"], hold["floor"]
    foot, up = place[:3, 3], place[:3, 2]
    crush = [c for c in (hold["mouth"],) + tuple(hold["paws"]) if c is not None]
    s["stalk"].matrix_world = props._matrix(place)
    stage.hide(s["stalk"], False)
    stage.hide(s["stalk_sift"], True)
    dust, chips, haze = [], [], []
    # A cough of ash from his mouth, that hangs a moment and sinks.
    if hold["mouth"] is not None:
        props._add(dust, chips, _puff(150, 20, foot + up * hold["mouth"], speed=0.3, up=0.08, spread=0.03, born=0.0, within=0.12))
        mouth = fx.burst(28, 50, foot + up * hold["mouth"], speed=0.35, up=0.05, spread=0.03, size=(0.035, 0.07), life=(1e6, 1e6), within=0.15)
        haze.append((mouth, 5.0))
    dust += _pour(stage)
    rng = np.random.default_rng(11)
    lift = np.linalg.inv(place)
    for i, (piece, rest) in enumerate(zip(s["pieces"], s["rest"])):
        late, spin, sideways, axis = rng.uniform(0.0, 0.04), rng.uniform(70.0, 220.0) * rng.choice((-1.0, 1.0)), rng.normal(0.0, 1.0, 3), rng.normal(0.0, 1.0, 3)
        at, half = rest[2, 3], 0.5 * props.PIECE * float(np.linalg.norm(rest[:3, 2]))
        if hold["mouth"] is not None and abs(at - hold["mouth"]) < half:
            stage.hide(piece, True)                               # bitten: it is the ash from his mouth
            continue
        # It comes away when the crumbling reaches it, from the nearest place it was held, and
        # falls away from there, turning end over end.
        nearest = min(crush, key=lambda c: abs(at - c))
        away = 1.0 if at > nearest else -1.0
        start = 0.03 + 0.42 * max(0.0, abs(at - nearest) - half) + late
        whole = place @ rest
        middle, shape = whole[:3, 3], whole[:3, :3]
        throw = up * away * 0.06 + sideways * (0.03, 0.03, 0.0) - (0.0, 0.0, 0.03)
        axis = props._unit(np.cross(up, axis))
        high = middle[2] - floor - props.DOWN
        meet = (throw[2] + math.sqrt(throw[2] ** 2 + 2.0 * fx.MOON * high)) / fx.MOON if high > 0.0 else 0.0
        age = t - start
        if age < 0.0:
            piece.matrix_basis = props._matrix(rest)
        elif age < meet:
            fell = np.eye(4)
            fell[:3, :3] = props._about(axis, spin * age) @ shape
            fell[:3, 3] = middle + throw * age - (0.0, 0.0, 0.5 * fx.MOON * age * age)
            piece.matrix_basis = props._matrix(lift @ fell)
        stage.hide(piece, bool(age >= meet))
        # Where it parts from the rest, a little ash; where it meets the ground, it shatters:
        # a slump of ash, and chips of its shell that skitter and lie.
        props._add(dust, chips, _puff(10, 100 + i, middle - up * away * half, speed=0.12, up=0.0, spread=0.04, born=start, within=0.05, fine=0.6))
        lying = props._about(axis, spin * meet) @ up
        landed = middle + throw * meet - (0.0, 0.0, 0.5 * fx.MOON * meet * meet)
        scatter = np.random.default_rng(200 + i)
        inside = landed + scatter.uniform(-half, half, (50, 1)) * lying + scatter.normal(0.0, 0.03, (50, 3))
        inside[:, 2] = np.maximum(inside[:, 2], floor + 0.01)
        props._add(dust, chips, _puff(40, 300 + i, inside[:40], speed=0.22, up=0.15, spread=0.01, born=start + meet, within=0.04))
        chip = fx.burst(10, 400 + i, inside[40:], speed=0.3, up=0.35, spread=0.01, size=(0.006, 0.014), life=(1e6, 1e6), within=0.04)
        chip["born"] = chip["born"] + start + meet
        chips.append((chip, 2.0))
    props._settle(stage, "stalk_dust", dust, t, floor, round_=True)
    props._settle(stage, "stalk_haze", haze, t, floor, round_=True, thin=True)
    props._settle(stage, "stalk_chips", chips, t, floor)


# ---------------------------------------------------------------- what the shot adds

BEHIND = (-0.3, 0.42, 11.0)                 # the stalks hidden behind him: from and to, across the picture (-1 to 1), and how far off
CLOSE_BEHIND = (-0.45, 0.45)                # and from and to across the picture once the camera has come in
NEAR = (0, 12, 23)                          # the stalks nearest the lens, at the edges of the wide picture (with the set's hero stalk): in shadow
STUMP = 0.42                                # how tall the stump is that the stalk is broken from
LEANS = 22.0                                # and how far the stalk leans out of it, towards his way: broken, and hanging by its splinters
CLOSE_EYE, CLOSE_LOOK = _eye_look(1.0)       # the camera once it has come in (from frame PUSH[0] + PUSH[1] to the end)
GOLD_AT = (-0.3, 0.74)                      # where the gold point is seen in that camera's picture: high in the tree behind him, up and to our left of his head
GOLD = _ray(GOLD_AT[0], GOLD_AT[1], 19.5, CLOSE_EYE, CLOSE_LOOK)     # in front of the great tree's trunk (21 m off there), which is dark behind it
GOLD_SIZE = 0.018                           # how big its glow is (its ball's radius), as a part of the picture's width
GOLD_GLOWS = (7.0, 112.0)                   # how bright its soft glow is, and its middle: a small hot point, which the bloom spreads
KEY_FROM = (262.0, 55.0, 3.0)               # where its light on him comes from: a bearing from his head, how high (degrees), how far (metres)
KEY = 2000.0                                # and how strong it is, in watts: bright enough that his white face glows, a bright cream, and is not stained a tan (as by a dim gold); more, and his black fur goes brown
KEY_HUE = "#ffc878"                         # its colour: the lantern's gold (world.GOLD), as a bright light of it is on white
KEY_SPOT = (13.0, 0.9, 0.8)                 # its cone (degrees), how soft its edge is, and how big the light is: a soft pool on him, and little of the floor
CATCH = (30.0, 1.5, 0.0)                    # the gold in his eyes: watts (more, and his black fur shines brown), how far off, and how far over each eye's middle
COLD_GLINT = 108                            # from this frame on, the Earth's light (sky.earth's) is not seen in his eyes: only the gold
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


def _gold_material(stage):
    """The gold point's own glow (the set's halo is made for the lantern seen from the valley
    floor, and dome.lantern sets how bright it is): a soft glow that falls off fast, with a hot
    middle, small and crisp, that the bloom spreads. Only the near side of the ball glows (see
    dome._halo). How bright it is is the node "Strength"'s second input, set in tick."""
    import bpy
    from kit.stage import colour
    m = bpy.data.materials.new("grove_gold")
    tree = m.node_tree
    tree.nodes.clear()
    add, link = tree.nodes.new, tree.links.new

    def maths(how, a, b):
        node = add("ShaderNodeMath")
        node.operation = how
        for socket, value in zip(node.inputs, (a, b)):
            if isinstance(value, (int, float)):
                socket.default_value = value
            else:
                link(value, socket)
        return node.outputs["Value"]

    edge = add("ShaderNodeLayerWeight")
    edge.inputs["Blend"].default_value = 0.5
    middle = maths("SUBTRACT", 1.0, edge.outputs["Facing"])                  # 1 in the middle of the ball, 0 at its rim
    soft = maths("POWER", middle, 6.0)
    hot = maths("MULTIPLY", maths("POWER", middle, 80.0), GOLD_GLOWS[1] / GOLD_GLOWS[0])
    near = maths("SUBTRACT", 1.0, add("ShaderNodeNewGeometry").outputs["Backfacing"])
    glow = maths("MULTIPLY", maths("ADD", soft, hot), near)
    strength = add("ShaderNodeMath")
    strength.operation = "MULTIPLY"
    strength.name = "Strength"
    link(glow, strength.inputs[0])
    light = add("ShaderNodeEmission")
    light.name = "Glow"
    light.inputs["Color"].default_value = colour(world.GOLD)
    link(strength.outputs["Value"], light.inputs["Strength"])
    both = add("ShaderNodeAddShader")
    link(add("ShaderNodeBsdfTransparent").outputs["BSDF"], both.inputs[0])
    link(light.outputs["Emission"], both.inputs[1])
    link(both.outputs["Shader"], add("ShaderNodeOutputMaterial").inputs["Surface"])
    return m


def _key_place():
    """Where the lantern's light on him comes from (KEY_FROM), and where it looks: his head as
    he sits and looks up."""
    head = np.array(STAND) + np.array([0.0, 0.0, 0.8])
    b, up, far = math.radians(KEY_FROM[0]), math.radians(KEY_FROM[1]), KEY_FROM[2]
    return head + far * np.array([math.sin(b) * math.cos(up), math.cos(b) * math.cos(up), math.sin(up)]), head


def _catches(stage):
    """Where the gold in his eyes is seen from, as he is in this frame: for each eye, the place
    (CATCH[1] metres off) from which a light glints in it, a little over its middle (CATCH[2]),
    as the camera sees it. His eyes are his wet shine either side of his nose."""
    take, place = stage.take, props._np(stage.pao.matrix_world)
    head = place @ np.asarray(take["head"], float)
    wet = take["shine"] > 0.5
    at = take["corners"][wet] @ place[:3, :3].T + place[:3, 3]
    way = take["normals"][wet] @ place[:3, :3].T
    across = (at - head[:3, 3]) @ head[:3, 0]
    eye = np.array(stage.eye.matrix_world.translation)
    out = []
    for one in (across < -0.03, across > 0.03):
        middle = at[one].mean(0)
        n = props._unit(props._unit(way[one].mean(0)) + CATCH[2] * head[:3, 2])
        v = props._unit(eye - middle)
        out.append(middle + CATCH[1] * (2.0 * float(n @ v) * n - v))
    return out


def _ashen(s):
    """The stalk's dust, which props.stalk makes chalk-white, made stone ash for this shot (see
    ASH): darker, duller, and more solid, each mote less of a veil."""
    from kit.stage import colour
    for key, hue, glow, see in (("chalk", ASH, 0.04, 0.75), ("haze", ASH_HAZE, 0.03, 0.3), ("crumbs", ASH_CHIPS, 0.06, 1.0)):
        for node in s[key].node_tree.nodes:
            if node.bl_idname == "ShaderNodeBsdfDiffuse":
                node.inputs["Color"].default_value = colour(hue)
            elif node.bl_idname == "ShaderNodeBsdfTranslucent":
                node.inputs["Color"].default_value = tuple(0.35 * v for v in colour(hue)[:3]) + (1.0,)
            elif node.bl_idname == "ShaderNodeEmission" and node.name == "Glow":
                node.inputs["Color"].default_value = colour(hue)
                node.inputs["Strength"].default_value = glow
            elif node.bl_idname == "ShaderNodeMath" and node.operation == "MULTIPLY":
                node.inputs[1].default_value = see                 # how much of each soft mote is there (props._chalky's `see`)
            elif node.bl_idname == "ShaderNodeMixShader" and not node.inputs["Factor"].is_linked:
                node.inputs["Factor"].default_value = see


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
    off, and not against a fence of pale ones as pale as he is. Stumps and fallen tops stay. The
    camera comes in on him (PUSH): those behind him from where it starts, from where it ends
    (CLOSE_BEHIND) and from places between are hidden."""
    grove = stage.kept["set"]["grove"]
    short = (grove["grove_stump"].data, grove["grove_top"].data)
    half = 18.0 / LENS
    views = []
    for k in np.linspace(0.0, 1.0, 6):
        eye, look = _eye_look(k) if k > 0.0 else (np.array(EYE), np.array(LOOK))
        ahead = (look - eye) / np.linalg.norm(look - eye)
        side = np.cross(ahead, (0.0, 0.0, 1.0))
        side /= np.linalg.norm(side)
        him = float((_pivot() - eye) @ ahead)
        band = np.array(BEHIND[:2]) * (1.0 - k) + np.array(CLOSE_BEHIND) * k
        views.append((eye, ahead, side, him, band))
    for thing in stage.kept["set"]["stalks"]:
        if thing.data in short:
            continue
        at = np.array(thing.matrix_world.translation)
        for eye, ahead, side, him, band in views:
            to = at - eye
            far = float(to @ ahead)
            across = float(to @ side) / far / half if far > 0.1 else 9.0
            if him < far < BEHIND[2] and band[0] < across < band[1]:
                stage.hide(thing)
                break


def _in_shadow(stage, things):
    """Puts things out of the sun (light linking), as if in the shadow of the stalks about them:
    the stalks nearest the lens, big, soft and as pale as he is, drew the eye from him; dark,
    they frame him."""
    import bpy
    shaded = bpy.data.collections.new("grove_shaded")
    for thing in things:
        for part in [thing] + list(thing.children_recursive):
            shaded.objects.link(part)
    for one in shaded.collection_objects:
        one.light_linking.link_state = "EXCLUDE"
    stage.kept["set"]["sun"].light_linking.receiver_collection = shaded


def dress(stage):
    kept = stage.kept
    grove = kept["set"]["grove"]
    # Two stalks between the camera and him, out of the picture; and those right behind him.
    for i in (42, 111):
        stage.hide(kept["set"]["stalks"][i])
    _behind_him(stage)
    _in_shadow(stage, [kept["set"]["stalks"][i] for i in NEAR] + [kept["set"]["hero"]])
    # The stump, and the stalk broken from it.
    foot, kept["on_stump"] = _stump_place()
    stump = stage.copy(grove["grove_stump"], at=tuple(foot), turn=(0.0, 0.0, 40.0), size=(1.25, 1.25, STUMP / 2.25), name="grove_his_stump")
    stage.hide(stump, False)
    kept["stalk"] = props.stalk(stage)
    _ashen(kept["stalk"])
    kept["then"] = _then(stage)
    kept["broke"] = _held(stage, BITE)
    kept["palms"] = _palms(stage)
    # The gold point: the lantern's glow, copied to where the camera can see it.
    kept["gold"] = stage.copy(kept["set"]["halo"], at=tuple(GOLD), name="grove_gold")
    kept["gold"].data = kept["gold"].data.copy()
    kept["gold"].data.materials.clear()
    kept["gold"].data.materials.append(_gold_material(stage))
    far = float(np.linalg.norm(GOLD - CLOSE_EYE))
    stage.place(kept["gold"], size=GOLD_SIZE * far * 36.0 / LENS)
    # Its light on his face: warm, from high up on our left, the side the gold point is on, and
    # from where he looks (up, and to our left), a little to our side of it, so that the face he
    # lifts to it is lit, and we see it lit: bright, soft-edged, a glow on his white, which reads
    # as gold and not as a brown stain (a dim gold on white is a tan). It falls on his head and
    # shoulders, less on the rest of him, and the cold light still shapes him below.
    at, head = _key_place()
    kept["key"] = stage.spot(at=tuple(at), look=tuple(head), strength=0.0, colour=KEY_HUE, cone=KEY_SPOT[0], edge=KEY_SPOT[1],
                             size=KEY_SPOT[2], name="GroveKey")
    # And a glint of it in each of his eyes: lights that only glossy rays see (no light on his
    # fur, no shadow), placed each frame so that they glint in his eyes (see _catches), and that
    # light nothing but him (light linking: on the floor they would shine as a gold smear).
    import bpy
    kept["glinted"] = bpy.data.collections.new("grove_glinted")
    kept["catch"] = []
    for i in range(2):
        glint = stage.lamp(at=tuple(head), strength=0.0, colour=world.GOLD, size=0.02, name="GroveGlint%d" % i)
        for way in ("visible_diffuse", "visible_transmission", "visible_volume_scatter"):
            setattr(glint, way, False)
        glint.light_linking.receiver_collection = kept["glinted"]
        kept["catch"].append(glint)
    # The Earth's light, blue, glints in his far eye as he turns up to the gold (and is the cold
    # highlight there): from just before the gold comes on, it no longer glints in anything.
    kept["earthlight"] = stage.thing("Earthlight")
    kept["dust"] = _motes_material(stage, "grove_dust", "#b4b0a6")
    kept["puff"] = props._chalky(stage.paint("grove_puff", world.ASH, rough=1.0), world.ASH, see=0.35, soft=True)
    kept["puffs"] = fx.burst(PUFF, 9, (STAND[0], STAND[1], STAND[2] + 0.06), speed=0.7, up=0.12, spread=(0.22, 0.22, 0.02),
                             size=(0.015, 0.045), life=(2.5, 3.5))


def tick(stage, t):
    kept = stage.kept
    gold = _gold(t)
    dome.lantern(stage, gold)               # 0 until the first blink: no gold before it
    kept["gold"].active_material.node_tree.nodes["Strength"].inputs[1].default_value = GOLD_GLOWS[0] * gold
    stage.lit(kept["key"], KEY * gold)
    if stage.pao is not None and stage.pao.name not in kept["glinted"].objects:
        kept["glinted"].objects.link(stage.pao)
    for glint, at in zip(kept["catch"], _catches(stage) if gold > 0.0 else ((0.0, 0.0, -60.0),) * 2):
        glint.location = tuple(at)
        stage.lit(glint, CATCH[0] * gold)
    kept["earthlight"].visible_glossy = t * 24.0 < COLD_GLINT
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
