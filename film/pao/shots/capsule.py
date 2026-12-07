"""Panting from the climb, he finds the capsule and lifts it to his mouth.

A stand-in, so that the film can be listed and checked while the shot is being animated."""
FRAMES = 90
SET = "loft"
CUES = {"rises": 0.000, "sees": 0.625, "sniff": 1.250, "smack": 1.875, "lifts": 2.167, "mouth": 2.917}


def act(t):
    return None


def camera(t):
    return dict(at=(0.0, -6.0, 1.6), look=(0.0, 0.0, 1.0), lens=28)
