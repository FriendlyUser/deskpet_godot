"""He closes his mouth and hugs it; the panel bursts.

A stand-in, so that the film can be listed and checked while the shot is being animated."""
FRAMES = 195
SET = "loft"
CUES = {"rumble": 0.625, "closes": 1.250, "hug": 3.000, "tap": 3.333, "sway": 5.000, "creak": 5.833, "crack": 6.250, "alarm": 6.500, "portrait": 6.917, "blink": 7.500, "exits": 7.750}


def act(t):
    return None


def camera(t):
    return dict(at=(0.0, -6.0, 1.6), look=(0.0, 0.0, 1.0), lens=28)
