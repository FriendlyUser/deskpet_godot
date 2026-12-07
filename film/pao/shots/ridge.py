"""The dead Moon, the Earth, and one gold light left blinking.

A stand-in, so that the film can be listed and checked while the shot is being animated."""
FRAMES = 75
SET = "moon"
CUES = {"blink1": 0.292, "lands": 1.125, "blink2": 1.542, "red_dies": 1.750, "looks_up": 2.083, "blink3": 2.792}


def act(t):
    return None


def camera(t):
    return dict(at=(0.0, -6.0, 1.6), look=(0.0, 0.0, 1.0), lens=28)
