"""The Moon: outside, on top of the dome (block-in)."""
import math

from kit import sets

from .. import sky, world
from . import moon_terrain as land

HATCH_Z = 0.10


def build(stage):
    shell = stage.bring(sets.made("pao/sets/shell.forma"), at=(0.0, 0.0, -world.DOME))
    hatch = stage.bring(sets.made("pao/props/hatch.forma"), at=(0.0, 0.0, HATCH_Z), turn=180.0)
    stage.hide(shell[world.CRACK])
    corners, triangles = land.ground()
    regolith = stage.paint("regolith", world.ASH, rough=1.0)
    stage.shape("plain", corners, triangles, material=regolith)
    pod_z = land.height(*land.POD)
    pod = stage.bring(sets.made("pao/props/escape_pod.forma"), at=(land.POD[0], land.POD[1], pod_z), turn=160.0)
    stage.sun(at=tuple(100 * v for v in sky.SUN), strength=10.0, colour=world.SUNLIGHT, soft=0.5)
    sky.stars(stage, 3.0)
    sky.earth(stage)
    stage.bloom(0.3)
    return dict(shell=shell, hatch=hatch, pod=pod)


VIEWS = {
    "hatch": dict(at=(-2.6, -3.4, 0.9), look=(0.6, 1.0, 0.3), lens=28, pao=dict(at=(0.0, -1.9, HATCH_Z), heading=-30.0)),
    "ending": dict(at=(0.0, -3.0, 2.6), look=(2.0, 40.0, -6.0), lens=24, pao=dict(at=(0.0, 14.0, -1.9), heading=180.0)),
    "high": dict(at=(160.0, -260.0, 120.0), look=(0.0, 0.0, -30.0), lens=30),
}
