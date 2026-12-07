"""The caretakers' plan, in crayon.

A stand-in, so that the film can be listed and checked while the shot is being animated."""
FRAMES = 30
SET = "loft"
CUES = {"tick1": 0.000, "tick2": 0.625, "shadow": 0.917}


def act(t):
    return None


def camera(t):
    return dict(at=(0.0, -6.0, 1.6), look=(0.0, 0.0, 1.0), lens=28)
