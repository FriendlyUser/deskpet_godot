"""His breath clears the frost: a seed, asleep for 5,000 years.

A stand-in, so that the film can be listed and checked while the shot is being animated."""
FRAMES = 60
SET = "loft"
CUES = {"breath": 0.000, "clear": 0.500, "heart": 0.625}


def act(t):
    return None


def camera(t):
    return dict(at=(0.0, -6.0, 1.6), look=(0.0, 0.0, 1.0), lens=28)
