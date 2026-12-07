"""He leaps across the face of the Earth.

A stand-in, so that the film can be listed and checked while the shot is being animated."""
FRAMES = 90
SET = "moon"
CUES = {"leap": 0.000, "title": 1.000, "bell": 1.750, "rumble": 3.333}


def act(t):
    return None


def camera(t):
    return dict(at=(0.0, -6.0, 1.6), look=(0.0, 0.0, 1.0), lens=28)
