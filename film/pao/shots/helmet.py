"""The helmet, one-pawed; the airlock opens; silence.

A stand-in, so that the film can be listed and checked while the shot is being animated."""
FRAMES = 165
SET = "loft"
CUES = {"sees": 0.000, "tug": 0.500, "jam": 1.167, "hop": 1.750, "pop": 2.000, "latch1": 2.167, "latch2": 2.333, "readout": 2.417, "turns": 3.333, "slap": 4.167, "silence": 5.208, "breath": 5.708, "step": 5.833}


def act(t):
    return None


def camera(t):
    return dict(at=(0.0, -6.0, 1.6), look=(0.0, 0.0, 1.0), lens=28)
