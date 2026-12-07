"""The lid opens; a yawn; his tummy rumbles, and he pats it.

A stand-in, so that the film can be listed and checked while the shot is being animated."""
FRAMES = 75
SET = "vault"
CUES = {"lid": 0.000, "yawn": 0.500, "rumble": 1.750, "pat1": 2.167, "pat2": 2.417, "rise": 2.625}


def act(t):
    return None


def camera(t):
    return dict(at=(0.0, -6.0, 1.6), look=(0.0, 0.0, 1.0), lens=28)
