"""The room: what Forma made of room.forma, and its light."""
from kit import sets


def build(stage):
    room = stage.bring(sets.made("hello/sets/room.forma"))
    stage.glows("lamp", 30.0)                                  # the lamp's ball shows as a light...
    stage.lamp(at=(-1.5, 1.2, 1.6), strength=180, colour="#ffb45e", size=0.14, name="LampLight")   # ...and this is the light it gives
    stage.panel(at=(2.5, -3.0, 3.5), look=(0, 0, 0.6), strength=350, colour="#bcd4ff", size=3.0, name="Window")
    stage.sky("#04050a")
    stage.air("#1a2440", start=4.0, depth=14.0, thick=0.5)
    stage.bloom(0.4)
    return room


# Where to look at the room from, for `make.py hello tour room`.
VIEWS = {
    "wide": dict(at=(0.0, -6.5, 2.4), look=(0.0, 0.5, 0.9), lens=28, pao=dict(at=(0.0, 0.0, 0.0), heading=0.0)),
    "lamp": dict(at=(1.2, -2.6, 1.0), look=(-1.2, 1.0, 1.1), lens=50),
}
