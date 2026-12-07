"""Panda walks in, stops, and waves."""
from kit import acting, fx
from kit.panda import METRE, mf

FRAMES = 96
SET = "room"
STILLS = (0.8, 3.0)

WALKS = 2.0                                                     # seconds of walking, then it stops
CUES = {"stops": WALKS, "waves": WALKS + 0.3}                   # its moments, for the sound to be laid on
PATH = [(2.6, 0.9), (0.4, 0.3), (0.0, 0.0)]                     # where it walks, on the floor
SPEED = acting.WALK * METRE                                     # metres a second


def act(t):
    far = SPEED * (min(t, WALKS) - 0.25 * max(0.0, t - WALKS + 0.5) ** 2 * (t < WALKS))    # it slows over the last half second
    at, heading = acting.along(PATH, far)
    walking = acting.waddle(far / METRE)
    k = fx.smooth(t, WALKS - 0.1, 0.4)                          # from walking to standing
    standing = acting.clip("idle")(t)
    up = fx.smooth(t, WALKS + 0.2, 0.3)                         # the arm goes up, and waves
    standing["arm_r"] = mf.arm(10 + 105 * up + 14 * up * mf.bump(t * 2.5 % 1.0, 0.0, 1.0), 12 * up, 0, 6 * up)
    standing["head_tilt"] = 6 * up
    pose = acting.blend(walking, standing, k)
    turned = fx.mix(heading, 0.0, fx.smooth(t, WALKS - 0.3, 0.6))    # and it turns to face us
    return dict(pose, at=at, heading=turned)


def camera(t):
    return dict(at=fx.mix((1.2, -4.2, 1.1), (0.6, -3.4, 0.95), fx.smooth(t, 0.0, 4.0)), look=(0.3, 0.2, 0.62), lens=40)


def dress(stage):
    stage.kept["dust"] = stage.paint("Dust", "#d8c8a8", rough=1.0)


def tick(stage, t):
    places, sizes = fx.hang(300, 5, (-3, -2, 0.1), (3, 3, 2.6), t)
    stage.motes("Dust", places, sizes, material=stage.kept["dust"])
    stage.glows("lamp", 30.0 * fx.flicker(t, depth=0.25))
