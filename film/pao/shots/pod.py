"""The little ship from the drawing, its door open.

A stand-in, so that the film can be listed and checked while the shot is being animated."""
FRAMES = 45
SET = "moon"
CUES = {"ping": 0.917, "nod": 1.000, "crouch": 1.417}


def act(t):
    return None


def camera(t):
    return dict(at=(0.0, -6.0, 1.6), look=(0.0, 0.0, 1.0), lens=28)
