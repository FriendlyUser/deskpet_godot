"""The sound of the film: a chord, four notes on a bell, and Panda's steps."""
from kit.sound import Mix, bell, chorus, note, pad, room, thud

MASTER = dict(fade_out=0.5)


def score(film):
    mix = Mix(film.seconds)
    mix.lay(pad([note("A2"), note("E3"), note("C#4")], film.seconds, attack=1.0, release=1.5), gain=0.3, name="chord")
    tune = chorus([(note(n), 1.5) for n in ("E5", "A5", "C#6", "E6")], bell, gap=0.22)
    mix.lay(room(tune, 2.0, wet=0.4), at=film.at("wave", "waves"), gain=0.35, pan=0.15, name="hello")
    for k in range(6):                                          # a step every 0.32 seconds, as the waddle has them
        mix.lay(thud(0.2, 80), at=film.at("wave", 0.16 + 0.32 * k), gain=0.35, pan=0.4 - 0.08 * k, name="step")
    return mix
