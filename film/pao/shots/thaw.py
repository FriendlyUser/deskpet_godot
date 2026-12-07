"""The lid lifts in a pour of vapour; Pao sits up, yawns, hears his tummy rumble, pats it, and gets up.

S02. From the foot of the pod and to its right, at his own height: he sits left of the middle of the
picture, in the cold breath of the pod, and far behind him at the right the blast door stands in
the dark, soft, a thin grey line of light round it. He sits facing the foot of the pod, his back to
the door; when he gets up he looks round to it over his left shoulder, so his look goes to the
right of the picture, where the door is, and he leans that way to climb out, his near paw on the
rim. (His arms are too short to reach the bed beside him, or either rim sat upright: leant over,
the near paw just reaches the near one.)

The pod is dead (S01), and the only light is the room's own, cold, from above, and the vapour's.
Nothing is warm. Two narrow cold lights from high behind him edge his head and ears, which would
otherwise be lost against the dark room; they light him and his breath and nothing else, so that
the dead pod stays dark, and only his head as he sits: his black arms stay black, and lying under
the lid at first he is in the dark of the dead pod. The pod's readout is not seen here: it would
stand just under the door.
"""
import math

import numpy as np

from kit import acting, fx
from kit.panda import METRE, mf

from .. import moves
from ..sets import vault

FRAMES = 75
SET = "vault"
CUES = {"lid": 0.000, "yawn": 0.667, "rumble": 1.750, "pat1": 2.167, "pat2": 2.417, "rise": 2.500}
STILLS = (0.17, 0.58, 1.17, 1.62, 1.9, 2.17, 2.75, 3.08)

# Where he lies, and where he sits: a little to his left of the pod's middle (towards us), so that
# the paw nearer us can reach the rim when he gets up. He sits up about his hips, as anyone does,
# so he sits where his hips were as he lay: that is 0.28 m from `at` towards his feet, lying tipped
# back about PIVOT (vault._lying). Sat any further up the bed, his bottom slid there as he sat up.
ACROSS = 0.12
PIVOT = 120.0                               # the height he is tipped back about as he lies, in his own units
LIES = dict(at=(ACROSS, vault.PLACES["pod"]["at"][1], vault.BED), heading=0.0)
SITS = dict(at=(ACROSS, LIES["at"][1] + (mf.HIP[1] - PIVOT) * METRE, vault.BED), heading=0.0)
UP = (0.25, 0.65)                           # when he sits up, and how long it takes: frames 6 to 22, groggily, as the lid lifts
LIFT = 0.75                                 # how long the lid takes to lift, easing out of its seal and into its stop
HEAVY = (0.5, 0.1)                          # his lids, heavy with sleep, until he yawns
UNSEEN = (0, 1, 3, 5)                       # the dead pods (vault.DEAD) out of the picture
BEHIND = ("vault_wall_near", "vault_ribs_near")     # and the wall behind the camera
FROST = 0.5                                 # what is left of the frost on the lid: wake melts it to 0.7, and it goes on
GLASS = (0.97, 0.985, 1.0)                  # the lid's glass, all but clear, as in S01 (the set's tint made the dead pod teal inside)

# The vapour: the set's, but the breath in the pod and the sheet over its rim thin to a veil once
# they have poured, so that his feet, his belly and his paw are seen; the mist on the floor stays.
THINS = (0.85, 0.45)                        # from when, and over how long
VEIL = 0.18                                 # and how much of them is left

# The camera: at his height, from the foot of the pod and to its right. Locked off. It is focused on
# his face; the door is soft, ten metres behind him.
CAMERA = dict(at=(1.38, -5.85, 1.17), look=(0.27, -3.05, 0.9), lens=35, focus=(ACROSS, -3.6, 1.15), blur=1.2)
# Two cold lights from high behind him, out of the camera's sight and not seen in the glass: one
# over his head and one over his right shoulder. Each is narrow, and aimed at his head as he sits, so
# that it edges his head and ears and not his arms (lit from behind, his black arms read as pale
# flippers), nor him as he lies under the lid (he glowed in the dead pod). Where each is, its watts,
# and how wide its cone is, in degrees.
RIMS = (((-0.55, -1.75, 2.7), 900.0, 24.0), ((-1.25, -2.35, 2.25), 900.0, 20.0))
RIM_AT = (ACROSS, -3.33, 1.32)              # where they are aimed: his head, sat up

# The doorway in the far wall (vault.forma): how wide and how high, and the face of the door's
# frame, where the door shuts against it.
DOORWAY = (3.0, 3.2)
SHUTS = 7.0
# The thin line of light round the door, where it does not quite meet its frame: how wide it is,
# and how brightly it glows (grey, not the valley's warm light: it comes through grime).
SEAM = 0.022
SEAM_GLOW = 1.6
# A faint cold light on the far wall, so that the door and its stripes are just seen (the set's
# lamp there is amber, and is out: nothing warm yet). Watts.
FAR_WALL = 60.0
# The hazard stripes round the doorway, painted on the steel frame on the room's side of the wall
# (vault.forma's vault_portal: 0.35 wide round the opening, 0.18 out from the wall): how wide the
# band is, and each stripe; old paint, dulled.
BAND, STRIPE, PORTAL = 0.35, 0.12, 0.18


def _at(name):
    return CUES[name]


# How he takes hold of the rim to climb out: leant over to it, bowed, his body turned a little after
# his head; his near paw on the inner edge of the near rim, found with the model's own `reach`, once
# as he leans over to it and once as he has pushed himself up off the bed, his feet drawn in under
# him, so that it stays where it is put as he pushes (the place is from the point between his feet,
# in his own units: across, up and forward). His far arm hangs by his side, a little forward, bent: swung
# out and back behind him it was a pale flipper, and brought across his front its paw was a dark blot
# on his belly.
CLIMBS = dict(sway=12.0, bow=10.0, twist=12.0)
PUSHED = dict(bow=4.0, sway=17.0, crouch=0.2 * mf.SIT_DOWN)     # and pushed up: his bottom off the bed, his weight over the rim
RIM = (138.0, 80.0, 15.0)
_LEANT = dict(mf.sitting(), yaw=0.0, **CLIMBS)
_CLIMBING = dict(_LEANT, **PUSHED)
GRIP = tuple(mf.reach(1, tuple(mf.in_body(pose, RIM)), bent=6.0) for pose in (_LEANT, _CLIMBING))
REACH = mf.arm(-12, 14, 0, 26)
# His arms in the stretch: up, out and forwards, clear of his head and ears (the model's arms hang 41
# degrees out already, so 88 more is 39 above level), bent as far as the model draws well, and rolled
# so that his paws turn in. (Straight up and out in a Y, they were flat to us, and with the light
# behind him on them they read as a pair of pale flippers.) As the stretch is held they reach a little
# further, and shake.
STRETCH = (mf.arm(88, 34, 0, 27, 20), mf.arm(84, 38, 0, 28, 20))
REACHES, SHAKES = 6.0, 2.0                  # degrees


def _sat(t):
    """Sat up, as the app sits, and what he does sat there."""
    pose = dict(mf.sitting(), yaw=0.0, **SITS)
    pose["breath"] = 0.45 + 0.45 * math.sin(2 * math.pi * t / 2.6)
    up, low = 0.0, 0.0                          # his upper and lower lids
    look = [0.0, 0.0]
    nod = tilt = turn = 0.0

    # Heavy with sleep until he yawns; and once he is up, he sags, his head dropping, before the
    # yawn takes him.
    woken = 1 - mf.ramp(t, _at("yawn"), 0.1)
    up, low = HEAVY[0] * woken, HEAVY[1] * woken
    sag = mf.bump(t, UP[0] + UP[1] - 0.25, 0.5)
    pose["bow"] = pose.get("bow", 0.0) + 7 * sag
    nod += 8 * sag

    # His toes wiggle, both feet, out of step: he is glad of them.
    wig = mf.hold(t, 0.45, 1.6, 0.15)
    a, b = math.sin(2 * math.pi * 2.5 * t), math.sin(2 * math.pi * 2.5 * t + 2.2)
    lift = mf.hold(t, 0.4, 1.62, 0.22)            # and lifts them, so the soles are up over the rim
    for key, side, w in (("foot_l", -1, a), ("foot_r", 1, b)):
        f = mf.on_heel(side, mf.SOLES[3] + 8 * w * wig, mf.SOLES[4] + 7 * w * wig)
        pose[key] = (f[0], f[1] + 34 * lift, f[2] + 6 * lift, f[3], f[4])

    # A huge yawn, and a stretch with it: his arms go up, his back arches, his head goes back, his
    # mouth opens as wide as it goes and his eyes screw shut. Then it all lets go: his arms drop,
    # fast, forwards and bending, into his lap (the springs swing them on), and he slumps a little.
    # They go up fast too, and in front of him. (Raised or dropped slowly, or straight up and down
    # his sides, they hung level for frames: a scarecrow.)
    u = t - _at("yawn")
    wide = mf.ramp(u, 0.06, 0.3) * (1 - mf.ramp(u, 0.62, 0.22))
    out = mf.ramp(u, 0.26, 0.2) * (1 - mf.ramp(u, 0.6, 0.14))
    held = mf.ramp(u, 0.42, 0.18) * out
    flop = mf.bump(u, 0.24, 0.26) + mf.bump(u, 0.58, 0.24)
    up = max(up, mf.ramp(u, 0.06, 0.12) * (1 - mf.ramp(u, 0.72, 0.14)))
    low = max(low, 0.45 * wide)
    slump = mf.bump(u, 0.72, 0.4)
    pose.update(mouth=1.0 * wide, squash=-0.04 * out, bow=pose["bow"] - 7 * out + 5 * slump, twist=3 * out, breath=pose["breath"] + 1.3 * wide)
    nod += -14 * wide + 4 * slump
    tilt += 7 * wide
    for key, stretch in (("arm_l", STRETCH[0]), ("arm_r", STRETCH[1])):
        raised, forward, across, bent, rolled = mf.mix(pose[key], stretch, out)
        raised += held * (REACHES + SHAKES * math.sin(2 * math.pi * 9 * u))
        pose[key] = (raised, forward + 30 * flop, across, min(30.0, bent + 14 * flop), rolled)
    pose["ears"] = ((9 * wide, 7 * wide), (9 * wide, 7 * wide))

    # He looks about the dark room: his eyes go to his right and his head after them, with a blink
    # on the turn; then to his left. He is still looking that way when his tummy rumbles.
    right, right_head = mf.hold(t, 1.4, 1.6, 0.05), mf.hold(t, 1.43, 1.63, 0.1)
    left, left_head = mf.ramp(t, 1.59, 0.05), mf.ramp(t, 1.61, 0.12)
    up = max(up, mf.bump(t, 1.41, 0.17))

    # His tummy rumbles: it quivers, and he freezes where he is, caught out, then looks down at it
    # (eyes first), and pats it twice.
    u = t - _at("rumble")
    rumble = -math.sin(2 * math.pi * 3 * u) * mf.hold(u, 0.0, 0.6, 0.08) if u >= 0 else 0.0
    struck = mf.hold(u, 0.02, 0.5, 0.06)             # a small "o", his eyes wide, his ears back
    down, head_down = mf.hold(u, 0.16, 0.95, 0.2), mf.hold(u, 0.22, 0.95, 0.22)
    pose["plump"] += 0.1 * rumble
    pose["x"] = 1.4 * rumble
    # To his left he looks further round, past us (we are a little to his left): turned as far as
    # to his right, he looked into the lens.
    look[0] += 3.0 * left * (1 - mf.ramp(u, 0.16, 0.2)) - 2.6 * right
    look[1] -= 2.4 * down
    turn += 42 * left_head * (1 - mf.ramp(u, 0.22, 0.24)) - 26 * right_head
    nod += 14 * head_down
    pose["bow"] += 4 * head_down
    pose["ears"] = tuple((e[0] - 10 * struck, e[1] + 6 * struck) for e in pose["ears"])
    pose["mouth"] = max(pose.get("mouth", 0.0), 0.2 * struck)
    pose["pupil"] = 1.0 - 0.25 * struck
    # The pats: the paw nearer us comes to his belly and pats it, on the cues.
    near = mf.hold(t, 1.98, 2.66, 0.14)
    pat = max(mf.bump(t, _at("pat1") - 0.09, 0.18), mf.bump(t, _at("pat2") - 0.09, 0.18))
    paw = mf.mix(mf.on_belly(1, 1.0), mf.on_belly(1), pat)
    pose["arm_r"] = mf.mix(pose["arm_r"], paw, near)
    pose["plump"] += 0.03 * pat

    # He gets up: his eyes go first, to the door behind him over his left shoulder, then his head; he
    # leans over to the near rim and takes hold of it, and pushes himself up off the bed with it.
    u = t - _at("rise")
    eyes, head = mf.ramp(u, 0.0, 0.08), mf.ramp(u, 0.04, 0.24)
    grip, push = mf.ramp(u, 0.06, 0.22), mf.ramp(u, 0.2, 0.3)
    look[0] += 2.8 * eyes
    look[1] += 0.6 * eyes
    turn += 55 * head
    nod -= 5 * head
    pose["twist"] = pose.get("twist", 0.0) + CLIMBS["twist"] * head
    pose["sway"] = CLIMBS["sway"] * grip + (PUSHED["sway"] - CLIMBS["sway"]) * push
    pose["bow"] += CLIMBS["bow"] * grip + (PUSHED["bow"] - CLIMBS["bow"]) * push
    pose["crouch"] = mf.SIT_DOWN + (PUSHED["crouch"] - mf.SIT_DOWN) * push
    pose["arm_r"] = mf.mix(pose["arm_r"], mf.mix(GRIP[0], GRIP[1], push), grip)
    pose["arm_l"] = mf.mix(pose["arm_l"], REACH, mf.ramp(u, 0.12, 0.22))
    pose["plump"] *= 1 - push
    pose["foot_l"] = mf.mix(pose["foot_l"], (0.0, 0.0, 14.0, 0.0, -mf.FOOT_OUT), push)
    pose["foot_r"] = mf.mix(pose["foot_r"], (0.0, 0.0, 14.0, 0.0, -mf.FOOT_OUT), push)

    pose.update(eyes=mf.lids(min(1.0, up), low), look=tuple(look), head_nod=nod, head_tilt=tilt, head_yaw=turn)
    if u < 0:
        pose = moves.face(pose, "hungry", mf.hold(t, 1.95, 2.75, 0.2))
    else:
        pose = moves.face(pose, "wonder", 0.8 * mf.ramp(u, 0.0, 0.15))   # he has seen the light round the door
    return pose


def act(t):
    """He lies as S01 left him, awake but heavy with sleep, under the lid as it lifts, and an ear
    twitches; then he sits up into the vapour, groggily: his head first, up off the bed, and his body
    after it, turning about his hips (see SITS), and it sags once it is up (see `_sat`)."""
    lying = vault._lying(**LIES)
    twitch = mf.bump(t, 0.24, 0.13) + 0.6 * mf.bump(t, 0.37, 0.12)         # the ear nearer us flicks back, twice, as his head comes up
    ears = ((-8.0, -6.0), (-8.0 - 16.0 * twitch, -6.0 + 12.0 * twitch))
    lying.update(eyes=mf.lids(*HEAVY), pupil=1.1, mouth=0.18, head_tilt=-12.0, head_yaw=5.0, ears=ears)
    # His head is a little up off the bed, so that his face is seen over his tummy, and it comes up
    # further, first, as he sits up.
    lifts = (22 + 8 * mf.ramp(t, UP[0] - 0.07, 0.2)) * (1 - mf.ramp(t, UP[0] + 0.2, 0.35))
    k = fx.smooth(t, *UP)
    if k <= 0:
        return dict(lying, head_nod=lifts)
    if k >= 1:
        return _sat(t)
    pose = acting.blend(lying, _sat(t), k)
    pose["pivot"] = PIVOT
    back = math.radians(-pose["tip"])
    pose["at"] = (ACROSS, SITS["at"][1] - (mf.HIP[1] - pose.get("crouch", 0.0) - PIVOT) * METRE * math.sin(back), vault.BED)
    pose["head_nod"] = pose.get("head_nod", 0.0) + lifts
    pose["bow"] = pose.get("bow", 0.0) + 12 * mf.bump(t, UP[0], UP[1])     # he curls up as he comes
    return pose


def camera(t):
    return dict(CAMERA)


# ---------------------------------------------------------------- what the shot adds

def _lid(t):
    """The lid: heavy, it eases out of its seal, lifts, and eases into its stop (LIFT), where it
    bobs once."""
    return fx.smooth(t, 0.0, LIFT) + 0.03 * mf.settle(t, LIFT, 2.2, 5.0)


def _seam(stage):
    """The line of light round the door: four thin strips that glow, just in front of its edges."""
    x1, z0 = DOORWAY[0] / 2, vault.SILL
    x0, z1 = -x1, z0 + DOORWAY[1]
    y = SHUTS - 0.03
    w = SEAM
    bars = [(x0, x0 + w, z0, z1), (x1 - w, x1, z0, z1), (x0, x1, z1 - w, z1), (x0, x1, z0, z0 + w)]
    points, tris = [], []
    for a, b, c, d in bars:
        n = len(points)
        points += [(a, y, c), (b, y, c), (b, y, d), (a, y, d)]
        tris += [(n, n + 1, n + 2), (n, n + 2, n + 3)]
    glow = stage.glow("ThawSeam", "#c9d2da", SEAM_GLOW, lights=False)
    seam = stage.shape("ThawSeam", np.array(points), np.array(tris), material=glow)
    for way in ("visible_diffuse", "visible_glossy", "visible_shadow"):
        setattr(seam, way, False)
    return seam


def _clip(poly, x0, x1, y0, y1):
    """A shape cut to a box, edge by edge."""
    for axis, edge, keep in ((0, x0, 1), (0, x1, -1), (1, y0, 1), (1, y1, -1)):
        out = []
        for i, p in enumerate(poly):
            q = poly[i - 1]
            pin, qin = (p[axis] - edge) * keep >= 0, (q[axis] - edge) * keep >= 0
            if pin != qin:
                k = (edge - q[axis]) / (p[axis] - q[axis])
                out.append((q[0] + k * (p[0] - q[0]), q[1] + k * (p[1] - q[1])))
            if pin:
                out.append(p)
        poly = out
        if not poly:
            break
    return poly


def _hazard(stage):
    """Yellow stripes on the steel frame round the doorway, on the room's side of the wall: a band
    up each side and over the top, the steel dark between them. Seen from the pod they are soft,
    and nearly lost in the dark."""
    x1, z0 = DOORWAY[0] / 2 + BAND, vault.SILL
    z1 = z0 + DOORWAY[1] + BAND
    y = vault.HY - PORTAL - 0.002
    bands = [(-x1, -x1 + BAND, z0, z1), (x1 - BAND, x1, z0, z1), (-x1, x1, z1 - BAND, z1)]
    points, tris = [], []
    for a, b, c, d in bands:
        u = a + c - d - 2 * STRIPE
        while u < b:
            poly = _clip([(u, c), (u + STRIPE, c), (u + STRIPE + (d - c), d), (u + (d - c), d)], a, b, c, d)
            if len(poly) >= 3:
                n0 = len(points)
                points += [(px, y, pz) for px, pz in poly]
                tris += [(n0, n0 + i, n0 + i + 1) for i in range(1, len(poly) - 1)]
            u += 2 * STRIPE
    return stage.shape("ThawHazard", np.array(points), np.array(tris), material=stage.paint("ThawHazard", "#9c8634", rough=0.75))


def _muted(name, saturation=0.2, value=0.75):
    """A material of the set with its colour drained, for this shot: the rust of the ramp, under
    the door, read warm against the cold of everything else."""
    import bpy
    tree = bpy.data.materials[name].node_tree
    bsdf = tree.nodes["Principled BSDF"]
    into = bsdf.inputs["Base Color"]
    drain = tree.nodes.new("ShaderNodeHueSaturation")
    drain.inputs["Saturation"].default_value, drain.inputs["Value"].default_value = saturation, value
    if into.links:
        tree.links.new(into.links[0].from_socket, drain.inputs["Color"])
    else:
        drain.inputs["Color"].default_value = into.default_value
    tree.links.new(drain.outputs["Color"], into)


def _thin(stage, t):
    """The vapour in the pod and over its rim, thinned (see THINS)."""
    kept = stage.kept["set"]
    k = 1.0 - (1.0 - VEIL) * fx.smooth(t, *THINS)
    for sheet in (*kept["tub"], kept["pour"]):
        sheet.active_material.node_tree.nodes["Amount"].outputs[0].default_value *= k


def _breath(stage):
    """His breath, frosted by the cold: a round soft cloud, square on to the camera, pale where it
    is thick, with a ragged edge. "Amount" sets how much of it there is."""
    import bpy
    m = bpy.data.materials.new("ThawBreath")
    tree = m.node_tree
    tree.nodes.clear()
    new, link = tree.nodes.new, tree.links.new
    where = new("ShaderNodeTexCoord")
    far = new("ShaderNodeVectorMath")
    far.operation = "LENGTH"
    link(where.outputs["Object"], far.inputs[0])
    grain = new("ShaderNodeTexNoise")
    grain.inputs["Scale"].default_value, grain.inputs["Detail"].default_value = 3.0, 4.0
    link(where.outputs["Object"], grain.inputs["Vector"])
    ragged = new("ShaderNodeMath")
    ragged.operation = "MULTIPLY_ADD"
    ragged.inputs[1].default_value = 0.45
    link(grain.outputs["Fac"], ragged.inputs[0])
    link(far.outputs["Value"], ragged.inputs[2])
    edge = new("ShaderNodeMapRange")
    link(ragged.outputs["Value"], edge.inputs["Value"])
    edge.inputs["From Min"].default_value, edge.inputs["From Max"].default_value = 0.2, 1.2
    edge.inputs["To Min"].default_value, edge.inputs["To Max"].default_value = 1.0, 0.0
    soft = new("ShaderNodeMath")
    soft.operation = "POWER"
    soft.inputs[1].default_value = 1.6
    link(edge.outputs["Result"], soft.inputs[0])
    amount = new("ShaderNodeValue")
    amount.name = "Amount"
    thick = new("ShaderNodeMath")
    thick.operation = "MULTIPLY"
    link(soft.outputs["Value"], thick.inputs[0])
    link(amount.outputs[0], thick.inputs[1])
    pale = new("ShaderNodeBsdfDiffuse")
    pale.inputs["Color"].default_value = (0.85, 0.92, 0.97, 1.0)
    # A little light of its own, so that it is seen in the dark at all; more, and it was a lamp
    # (at 0.6 it was a bright dot beside his head that read as a light in the room).
    glow = new("ShaderNodeEmission")
    glow.inputs["Color"].default_value = (0.75, 0.88, 1.0, 1.0)
    glow.inputs["Strength"].default_value = 0.35
    both = new("ShaderNodeAddShader")
    link(pale.outputs[0], both.inputs[0])
    link(glow.outputs[0], both.inputs[1])
    mix = new("ShaderNodeMixShader")
    link(thick.outputs[0], mix.inputs["Factor"])
    link(new("ShaderNodeBsdfTransparent").outputs[0], mix.inputs[1])
    link(both.outputs[0], mix.inputs[2])
    link(mix.outputs[0], new("ShaderNodeOutputMaterial").inputs["Surface"])
    n = 40
    ring = np.linspace(0, 2 * math.pi, n, endpoint=False)
    corners = np.concatenate([[[0.0, 0.0, 0.0]], np.c_[1.25 * np.cos(ring), 1.25 * np.sin(ring), np.zeros(n)]])
    tris = [[0, 1 + i, 1 + (i + 1) % n] for i in range(n)]
    cloud = stage.shape("ThawBreath", corners, np.array(tris), material=m)
    cloud.visible_shadow = cloud.visible_diffuse = False
    return cloud


# Where his breath comes out, in the set (at his lips, measured from the model), and when: as the
# yawn ends he glances to his right, and it comes out as his head is furthest round that way and
# lowest. How far it drifts: on out the way he faces, to the left of the picture, and up a little,
# quickly at first (DRIFT_RATE), so that it is clear of his face as he turns back the other way; it is
# gone in under half a second, before it is far from his mouth. (Breathed out as his mouth closed,
# with his head still sinking and turning, it rose across his eye: a glowing smudge on his face.
# Drifting for longer, it was a cloud apart from him; and straight out in front of him is towards us,
# and from here a cloud there sat on his cheek.)
BREATH_AT = (-0.055, -3.75, 1.055)
BREATHES = 0.85                             # seconds after the yawn's cue that he breathes out
DRIFTS = (-0.14, -0.12, 0.04)
DRIFT_RATE = 6.0                            # how quickly it slows: most of the way in a third of a second


def _puff(stage, t):
    """The breath cloud: out of his mouth, growing and rising a little, and gone in under half a second."""
    from mathutils import Matrix
    cloud = stage.kept["breath"]
    u = t - _at("yawn") - BREATHES
    amount = mf.ramp(u, 0.0, 0.08) * (1 - mf.ramp(u, 0.14, 0.22))
    stage.hide(cloud, amount <= 0.0)
    if amount <= 0.0:
        return
    size = 0.04 + 0.12 * (1 - math.exp(-3.0 * max(u, 0.0)))
    at = np.asarray(BREATH_AT) + np.asarray(DRIFTS) * (1 - math.exp(-DRIFT_RATE * max(u, 0.0)))
    eye = np.asarray(CAMERA["at"], float)
    toward = eye - at
    toward /= np.linalg.norm(toward)
    side = np.cross((0.0, 0.0, 1.0), toward)
    side /= np.linalg.norm(side)
    up = np.cross(toward, side)
    m = np.eye(4)
    m[:3, 0], m[:3, 1], m[:3, 2], m[:3, 3] = side * size, up * size, toward * size, at
    cloud.matrix_world = Matrix(m.tolist())
    cloud.active_material.node_tree.nodes["Amount"].outputs[0].default_value = 0.45 * amount


def dress(stage):
    kept = stage.kept["set"]
    # The readout is not seen (see above), nor what is behind the door.
    for name in ("pod_readout", "pod_readout_hood", "pod_leds", "pod_readout_chin", "pod_readout_arm"):
        stage.hide(kept["pod"][name])
    for name in ("ReadoutBig", "ReadoutSmall"):
        stage.hide(stage.thing(name))
    stage.hide(kept["outside"])
    stage.hide(kept["blade"])
    # Of the dead pods, only the two behind him at the left are in the picture: the rest cost
    # time all the same.
    for i in UNSEEN:
        stage.hide(kept["dead"][i][""])
    for name in BEHIND:
        stage.hide(kept["room"][name])
    stage.kept["seam"] = _seam(stage)
    stage.kept["hazard"] = _hazard(stage)
    _muted("vault_rust")
    # The room's light from above is not seen in the lid's glass (it made a pale pane of it).
    stage.thing("Top").visible_glossy = False
    wall = stage.panel(at=(0.0, vault.HY - 1.4, 4.3), look=(0.0, vault.HY, 2.6), strength=FAR_WALL, colour="#8ea7c8", size=(4.6, 1.0), name="ThawFarWall")
    vault._unseen(wall, glints=False)
    # The rim lights light him and his breath and nothing else: lighting the room too, they lit the
    # lid's frost and the vapour until the dead pod glowed as if it had its power back.
    import bpy
    for node in bpy.data.materials["pod_glass"].node_tree.nodes:
        if node.type == "BSDF_TRANSPARENT":
            node.inputs["Color"].default_value = (*GLASS, 1.0)
    lit = bpy.data.collections.new("ThawRimLit")
    for n, (at, watts, cone) in enumerate(RIMS):
        rim = stage.spot(at=at, look=RIM_AT, strength=watts, colour="#a9c4e6", cone=cone, edge=0.35, size=0.15, name="ThawRim%d" % n)
        vault._unseen(rim, glints=False)
        rim.light_linking.receiver_collection = lit
    stage.kept["rim_lit"] = lit
    stage.kept["breath"] = _breath(stage)
    lit.objects.link(stage.kept["breath"])


def _rim_lit(stage):
    """He is one of the things the rim lights light (see dress), whatever frame he is in."""
    lit = stage.kept["rim_lit"]
    if stage.pao is not None and stage.pao.name not in lit.objects:
        lit.objects.link(stage.pao)


def tick(stage, t):
    _rim_lit(stage)
    vault.power(stage, 0.0)
    vault.lamp(stage, 0.0)
    vault.door(stage, 0.0)
    vault.frost(stage, FROST)
    vault.lid(stage, _lid(t))
    vault.vapour(stage, t)
    _thin(stage, t)
    vault.dust(stage, t)
    _puff(stage, t)
