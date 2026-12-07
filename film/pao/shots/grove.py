"""The bamboo turns to dust; a gold light comes on in the tree.

A stand-in, so that the film can be listed and checked while the shot is being animated."""
FRAMES = 135
SET = "dome"
CUES = {"takes": 0.250, "catch1": 0.917, "catch2": 1.333, "throw": 1.500, "catch3": 1.750, "bite": 2.250, "rumble": 3.833, "sits": 4.250, "blink1": 4.583, "blink2": 4.833, "blink3": 5.000, "looks": 5.000}


def act(t):
    return None


def camera(t):
    return dict(at=(0.0, -6.0, 1.6), look=(0.0, 0.0, 1.0), lens=28)
