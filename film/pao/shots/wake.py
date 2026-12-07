"""The counter rolls over to 5,000, and Pao wakes.

A stand-in, so that the film can be listed and checked while the shot is being animated."""
FRAMES = 75
SET = "vault"
CUES = {"tick1": 0.000, "tick2": 0.625, "tick3": 1.250, "rolls": 1.875, "dies": 2.125, "eyes": 2.375, "gasp": 2.875}


def act(t):
    return None


def camera(t):
    return dict(at=(0.0, -6.0, 1.6), look=(0.0, 0.0, 1.0), lens=28)
