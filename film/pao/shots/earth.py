"""He pats the seed instead of his belly.

A stand-in, so that the film can be listed and checked while the shot is being animated."""
FRAMES = 90
SET = "moon"
CUES = {"rumble": 1.000, "belly": 1.667, "pat1": 2.625, "pat2": 2.917, "smile": 3.125, "glint": 3.417}


def act(t):
    return None


def camera(t):
    return dict(at=(0.0, -6.0, 1.6), look=(0.0, 0.0, 1.0), lens=28)
