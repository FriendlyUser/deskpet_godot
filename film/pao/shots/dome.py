"""The dead dome, and the cracked panel bleeding air.

A stand-in, so that the film can be listed and checked while the shot is being animated."""
FRAMES = 75
SET = "dome"
CUES = {"door": 0.000, "looks": 0.833, "smells": 1.875}


def act(t):
    return None


def camera(t):
    return dict(at=(0.0, -6.0, 1.6), look=(0.0, 0.0, 1.0), lens=28)
