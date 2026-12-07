"""He bounds up off the ridge and hangs against the face of the Earth, the seed glowing at his chest, looking down to the pod's gold light.

S13, the last shot. A lock-off, very low on the crown's steel, looking up: the crown's heavy
ring along the foot of the frame, the black sky and its stars at the left, where the title
comes, and the Earth huge in the upper middle. Pao springs up into the frame from behind the
ring at the lower right corner and rises in a long, slow arc from right to left across the
Earth, his feet paddling and his paws round the capsule all the way: from S07 on they never
leave it, and at the bell he only hugs it closer. Past the top of the arc he turns slowly over
and all but hangs there, drifting on down towards the pod and looking down and to the left at
its gold lamp. One tiny rumble at the end, and the film ends on this picture.

Cheats, as a cinema cheats. The Earth is moved to the upper middle and made about fifteen times
as wide as it truly is, its day side turned towards us, and its land is drawn dry: here the
Earth is blue, and green belongs to the seed. The sun is brought round behind the camera on
its right, low, to light his white fur. The Earth's light is made stronger, and stronger again
on him alone (Blender's light linking), for a blue rim round him that does not wash the ring.
The railing round the crown is taken away, as the camera stands where it would be, and so is
the plain beyond the ring, which would peep over it. The ring is painted darker, so that the
foot of the frame stays quiet. The pod is brought up and made bigger until it stands on the
ring's edge, low on the left, as the crayon drawing in S08 has it: a little ship on its legs,
its hatch open and its doorway lit, as S12 left it, and its gold lamp on its mast, with a soft
halo that swells on each blink so that it reads on a phone, and a faint warm glow on the
ground at its feet. His leap rises as a leap does, but slows over its top more than the Moon
would let it, so that he all but hangs there to the end; and as he hangs his eyes, and then
his head, go across the frame to the pod.
"""
import math

import numpy as np

from kit import fx
from kit.panda import METRE, mf

from .. import moves, props, sky, world
from ..sets import moon

FRAMES = 90
SET = "moon"
CUES = {"leap": 0.000, "title": 1.000, "bell": 1.750, "rumble": 3.333}
STILLS = (0.25, 0.5, 1.0, 1.75, 2.5, 3.0, 3.333, 3.708)

# ---------------------------------------------------------------- the camera

LENS = 24.0
LOOKS = 30.0                                 # the bearing it looks along: out over the crown's edge, the pod's way off to the left
PITCH = 20.0                                 # and how far up
STANDS = 5.6                                 # how far out from the hatch it stands, on the same bearing: just short of the heavy ring
LOW = 0.055                                  # how high its lens is over the steel: the ring's top is a little above it, and hides the plain
ROLL = -3.0                                  # tipped a little: the ridge runs down to the left, towards the pod
ACROSS = 18.0 / LENS                         # half the frame's width, as a slope (a 36 mm film)
UP = ACROSS * 9.0 / 16.0                     # and half its height


def _eye():
    x, y, _ = moon.bearing(LOOKS, STANDS)
    return np.array([x, y, moon.deck(STANDS) + LOW])


def _axes():
    """Which way the camera looks, and its right and its up."""
    ahead = np.array(sky.way(LOOKS, PITCH))
    right = np.cross(ahead, (0.0, 0.0, 1.0))
    right /= np.linalg.norm(right)
    up = np.cross(right, ahead)
    r = math.radians(ROLL)
    return ahead, right * math.cos(r) + up * math.sin(r), up * math.cos(r) - right * math.sin(r)


def _seen(x, y, far):
    """The place `far` metres from the camera that it sees at (x, y) in the frame: 0 to 1 from
    the left, and from the top."""
    ahead, right, up = _axes()
    way = ahead + (2.0 * x - 1.0) * ACROSS * right + (1.0 - 2.0 * y) * UP * up
    return _eye() + far * way / np.linalg.norm(way)


def _where(p):
    """Where a place is in the frame: (x, y), 0 to 1 from the left and from the top."""
    ahead, right, up = _axes()
    d = np.asarray(p, float) - _eye()
    z = d @ ahead
    return (0.5 + 0.5 * (d @ right) / (z * ACROSS), 0.5 - 0.5 * (d @ up) / (z * UP))


def camera(t):
    eye = _eye()
    return dict(at=tuple(eye), look=tuple(eye + _axes()[0] * 10.0), lens=LENS, roll=ROLL)


# ---------------------------------------------------------------- where things are in the frame

EARTH = (0.67, 0.37)                         # the middle of the Earth, in the frame
EARTH_HIGH = 0.65                            # and how much of the frame's height it fills: all of its circle shows
POD_LAMP = (0.2, 0.84)                       # the pod's gold lamp: low on the left, over the ring, and above the bottom 15 per cent, where a player's bar would hide it
POD_FAR = 120.0                              # how far off it is

# His leap: where the middle of him is as he leaves the steel (out of the frame, below the ring
# at the lower right corner) and at the top, and how far from the camera each is. At the top he
# fills two fifths of the frame's height. He starts far enough to the right for the arc to
# carry him a good way across the Earth, and the top is placed so that the last frame has him
# just where the crayon drawing in S08 has him (it is drawn to that frame).
FROM = (1.05, 1.3, 3.0)
TOP = (0.679, 0.43, 3.737)
BELLY = 92.0                                 # how high the middle of him is over his feet, in his units: he turns about it
RISE = 2.2                                   # the leap's own seconds to its top: frame 55
SLOW = 0.35                                  # how fast the leap goes by the end, of its own speed: he drifts on, slowly, down towards the pod
SLOWS = (1.5, 1.8)                           # when it starts to slow, and how long it takes to
FACING = (55.0, 75.0)                        # how far he is turned from going left towards us: as he springs, and at the end
OVER = 48.0                                  # how far he turns over at the end, in degrees, as we see it (anticlockwise)
OVER_AT = (2.35, 1.4)                        # when he starts to, and how long it takes
INTO = 16.0                                  # and how far he leans into the leap as he springs


def _leap_time(t):
    """The leap's own time at the shot's time t: the same at first, then slower and slower, so
    that he springs up off the steel and then all but hangs over the top of the leap. (The
    leap's speed falls from 1 to SLOW, eased, over SLOWS; this adds it up.)"""
    a, b = SLOWS
    u = min(max((t - a) / b, 0.0), 1.0)
    slowed = b * (u ** 3 - u ** 4 / 2.0) + max(0.0, t - a - b)
    return t - (1.0 - SLOW) * slowed


def _middle(t):
    """Where the middle of him is: thrown up off the steel, rising and slowing to the top of his
    leap, and drifting on, very slowly, past it."""
    a, b = _seen(*FROM), _seen(*TOP)
    p = _leap_time(t) / RISE
    out = a + (b - a) * np.array([p, p, 0.0])
    out[2] = a[2] + (b[2] - a[2]) * (1.0 - (1.0 - p) ** 2)
    return out


def _turn(t):
    """How he is turned, as a 3 x 3 turn of his own model's directions into the set's, and the
    pose's heading, yaw, lean and tip that make it: facing left and towards us (more towards us
    as he rises), leaning into the leap as he springs, and turned over as we see it, about the
    line from the camera to him, as he hangs at the top."""
    ahead, right, up = _axes()
    flat = props._unit((ahead[0], ahead[1], 0.0))
    across = props._unit((right[0], right[1], 0.0))
    facing = math.radians(fx.mix(FACING[0], FACING[1], fx.smooth(t, 0.8, 2.4)))
    face = -across * math.cos(facing) - flat * math.sin(facing)
    heading = math.degrees(math.atan2(face[0], -face[1]))
    h = math.radians(heading)
    axes = np.array([[1.0, 0.0, 0.0], [0.0, 0.0, -1.0], [0.0, 1.0, 0.0]])      # his model's directions as the set's
    put = np.array([[math.cos(h), -math.sin(h), 0.0], [math.sin(h), math.cos(h), 0.0], [0.0, 0.0, 1.0]]) @ axes
    over = INTO * (1.0 - fx.smooth(t, 0.2, 1.1)) + OVER * fx.smooth(t, OVER_AT[0], OVER_AT[1])
    seen = props._unit(_middle(t) - _eye())
    roll = put.T @ props._about(-seen, over) @ put                           # turned over as we see it, in his own terms
    lean = -math.degrees(math.asin(max(-1.0, min(1.0, roll[1, 0]))))
    tip = math.degrees(math.atan2(-roll[1, 2], roll[1, 1]))
    yaw = math.degrees(math.atan2(-roll[2, 0], roll[0, 0]))
    return put @ roll, heading, yaw, lean, tip


def _to_model(t, p):
    """A place in the set, in his model's own directions from the middle of him (in metres)."""
    turn = _turn(t)[0]
    return turn.T @ (np.asarray(p, float) - _middle(t))


# Where he looks. Ahead, up and to his right (our left), where he is going, and up, into the
# black, as he floats: each as his head's turn and nod there (a look up is a nod back), as
# he is. Then down to the left, where the pod is: a place in the frame and how far off, which
# he keeps his eyes on as he turns over. It is as far off as he is, so that his look goes
# across the frame to it, not back towards the lens (the pod itself is much further: looking
# at it truly, he would look away from us).
AHEAD = (-28.0, -14.0)
ABOVE = (-12.0, -30.0)
POD = (0.24, 0.90, 3.8)
POD_HEAD = 0.5                               # how much of that look his head does: his face turns three-quarter to it, and his eyes go on across


def _gaze(t, target, head=0.55):
    """His head's turn and nod, and his eyes' look, for looking at a place, as he is turned:
    his head does `head` of it, his eyes the rest."""
    if len(target) == 2:
        yaw, nod = target
    else:
        eyes = np.array([0.0, (196.0 - BELLY) * METRE, 0.05])
        d = _to_model(t, _seen(*target)) - eyes
        yaw = math.degrees(math.atan2(d[0], d[2]))
        nod = -math.degrees(math.atan2(d[1], math.hypot(d[0], d[2])))
    hy = max(-60.0, min(60.0, yaw * head))
    hn = max(-30.0, min(30.0, nod * head))
    rest = (max(-40.0, min(40.0, yaw - hy)), max(-30.0, min(30.0, hn - nod)))
    return np.array([hy, hn, rest[0] * 0.07, rest[1] * 0.07])


def _shift(t, start, eyes, head):
    """How far a look has gone over to a new place, as numbers to blend _gaze's by: his eyes
    first and quickly, his head after them and slower."""
    return np.array([fx.smooth(t, start + 0.08, head)] * 2 + [fx.smooth(t, start, eyes)] * 2)


SEES_POD = 1.54                              # when his eyes go to the pod: it blinks at frame 37, and the bell rings as his head comes round


def _looks(t):
    where = _gaze(t, AHEAD)
    where = where + (_gaze(t, ABOVE) - where) * _shift(t, 0.42, 0.2, 0.6)
    where = where + (_gaze(t, POD, POD_HEAD) - where) * _shift(t, SEES_POD, 0.1, 0.45)
    return where


# His arms: round the seed from the first frame to the last. From S07 on his paws never leave
# it, and here, weightless at last, he only holds it closer: as the bell rings his paws press
# in on the glass, and he curls round it (see "bow" in act). Floating them off it read, in the
# wide, as his paws thrown up.
HUG = props.ARMS["chest"]["arm_l"]
SQUEEZE = (-28.46, 67.69, 25.2, 13.4, 0.0)   # the paws a centimetre further in, on the glass (found with the model's reach)


def _arm(t, late=0.0):
    return mf.mix(HUG, SQUEEZE, fx.smooth(t - late, 1.7, 0.35))


def _feet(t):
    """His legs: stretched as he springs, the toes pointed; then paddling, slowly, in the air,
    one foot and then the other, slower still at the end."""
    stretch = 1.0 - fx.smooth(t, 0.05, 0.5)
    k = fx.smooth(t, 0.25, 0.8) * (1.0 - 0.35 * fx.smooth(t, 2.6, 1.0))
    a = 2.0 * math.pi * (t - 0.25) / 1.7 - 0.25 * max(0.0, t - 2.2)
    out = []
    for side in (1.0, -1.0):
        s, c = side * math.sin(a), side * math.cos(a)
        out.append((2.0 * k, (9.0 + 10.0 * s) * k - 6.0 * stretch, 10.0 * c * k - 3.0 * stretch, (10.0 + 16.0 * s) * k - 24.0 * stretch, 4.0 * k))
    return tuple(out)


def act(t):
    turn, heading, yaw, lean, tip = _turn(t)
    middle = _middle(t)
    lid = mf.blink(t, 0.62, 2.15)
    pose = dict(at=tuple(middle - np.array([0.0, 0.0, BELLY * METRE])), heading=heading, stand=False, pivot=BELLY,
                yaw=yaw, lean=lean, tip=tip, arm_l=_arm(t), arm_r=_arm(t, 0.08), breath=0.5 + 0.5 * math.sin(2.0 * math.pi * t / 3.4),
                eyes=mf.lids(lid, 0.0))
    pose["foot_l"], pose["foot_r"] = _feet(t)

    # The spring: stretched and arched as he leaves the steel, a little give after it; then
    # curled round the seed as he hugs it closer.
    pose["squash"] = -0.08 * (1.0 - fx.smooth(t, 0.0, 0.35)) + 0.025 * mf.bump(t, 0.3, 0.5)
    pose["bow"] = -6.0 * (1.0 - fx.smooth(t, 0.0, 0.5)) + 4.0 * fx.smooth(t, 1.7, 0.7)
    pose["crouch"] = 5.0 * fx.smooth(t, 0.3, 0.8)

    where = _looks(t)
    pose.update(head_yaw=float(where[0]), head_nod=float(where[1]), look=(float(where[2]), float(where[3])))

    # His face: set as he springs; wonder as he floats up, weightless; and once he has seen the
    # pod, tender, and the beginning of a smile.
    pose = moves.face(pose, "resolve", 0.7 * (1.0 - fx.smooth(t, 0.1, 0.4)))
    pose = moves.face(pose, "wonder", fx.smooth(t, 0.25, 0.4) * (1.0 - fx.smooth(t, 1.6, 0.5)))
    pose = moves.face(pose, "tender", 0.7 * fx.smooth(t, 1.65, 0.5))
    pose = moves.face(pose, "happy", 0.25 * fx.smooth(t, 1.9, 0.7))

    # His ears, in the helmet: blown back as he springs, floating up as he rises.
    back = 1.0 - fx.smooth(t, 0.05, 0.4)
    lift = fx.smooth(t, 0.3, 0.6) * (1.0 - 0.5 * fx.smooth(t, 1.8, 0.8))
    ears = pose.get("ears", ((0.0, 0.0), (0.0, 0.0)))
    pose["ears"] = tuple((o + 10.0 * back - 6.0 * lift, b + 14.0 * back - 8.0 * lift) for o, b in ears)

    # The last word: one tiny rumble in his tummy, under the bell's ring.
    u = t - CUES["rumble"]
    if u >= 0.0:
        pose["plump"] = pose.get("plump", 0.0) + 0.035 * math.sin(2.0 * math.pi * 6.0 * u) * math.exp(-5.0 * u)
        twitch = mf.kick(t, CUES["rumble"], 6.0)
        pose["ears"] = tuple((o + 2.0 * twitch, b + 3.0 * twitch) for o, b in pose["ears"])
    return pose


# ---------------------------------------------------------------- the sky, the sun, the pod

def _turning(a, b):
    """The 3 x 3 turn that takes the direction a to the direction b, the short way."""
    a, b = props._unit(a), props._unit(b)
    axis = np.cross(a, b)
    if np.linalg.norm(axis) < 1e-9:
        return np.eye(3)
    return props._about(axis, math.degrees(math.acos(max(-1.0, min(1.0, float(a @ b))))))


SUN = (150.0, 10.0)                          # the sun: so far round to the right of the camera (behind it), and so high
EARTHLIGHT = 2.5                             # the Earth's light on everything (the set has 0.35): a soft blue sheen along the ring
RIM = 6.0                                    # and more of it on him alone, for his blue rim (see _rim_on)
RIM_FROM = (0.53, 0.3)                       # the part of the Earth both are aimed from: the part to his left, the side the sun does not light
SPIN = 80.0                                  # which face of the Earth is turned to us (sky.earth's spin): ocean and cloud, blue
RAILING = ("top_posts", "top_rails", "top_gate", "top_chain")
BEHIND = ("plain", "plain_pod", "boulders")   # the plain beyond the ring: never seen from down here, but a far hill would peep over it
RING = "#2b2e33"                             # the crown's heavy ring, darker than the set has it: the foot of the frame stays quiet
LAND = "#7a6448"                             # the Earth's land, all of it: dry, so that no green is on the screen but the seed's


def _land(ball):
    """The Earth's forests drawn as dry land, in this shot alone: here the Earth is blue, and
    green belongs to the seed."""
    from kit.stage import colour
    green = np.array(colour(sky.GREEN))
    for node in ball.material_slots[0].material.node_tree.nodes:
        for socket in node.inputs:
            if socket.type == "RGBA" and not socket.is_linked and np.allclose(np.array(socket.default_value), green, atol=1e-4):
                socket.default_value = colour(LAND)


def _sky(stage):
    """The Earth where this shot wants it: the sky turned so that the same face of it shows,
    made big, its day side towards us and a little to the right, where the sun is; and its
    light coming from there, as wide as it is. The sun brought round to the right."""
    import bpy
    from kit.stage import _aim
    eye = _eye()
    way = props._unit(_seen(EARTH[0], EARTH[1], 1.0) - eye)
    turn = np.eye(4)
    turn[:3, :3] = _turning(sky.EARTH, way)
    ball = stage.kept["set"]["earth"]
    ball.location = tuple(way * sky.FAR)
    ball.rotation_euler = props._matrix(turn @ props._turn(23.0, 0.0, SPIN)).to_euler()
    wide = 2.0 * math.atan(EARTH_HIGH * UP)
    k = math.tan(wide / 2.0) / math.tan(math.radians(7.0))
    ball.scale = (k, k, k)
    ahead, right, up = _axes()
    day = props._unit(-way + 0.55 * right + 0.15 * up)
    for node in ball.material_slots[0].material.node_tree.nodes:
        if node.bl_idname == "ShaderNodeVectorMath" and node.operation == "DOT_PRODUCT":
            node.inputs[1].default_value = tuple(float(v) for v in day)
    _land(ball)
    rim = props._unit(_seen(RIM_FROM[0], RIM_FROM[1], 1.0) - eye) * 100.0
    for name, strength in (("Earthlight", EARTHLIGHT), ("Rim", RIM)):
        light = bpy.data.objects.get(name) or stage.sun(colour=world.EARTHLIGHT, name=name)
        _aim(light, tuple(rim), (0.0, 0.0, 0.0))
        light.data.energy = strength
        light.data.angle = 0.5 * wide
    sun = np.array(sky.way(LOOKS + SUN[0], SUN[1]))
    _aim(bpy.data.objects["Sun"], tuple(sun * 100.0), (0.0, 0.0, 0.0))


# The pod's lamp as the camera sees it: how big each glow round it is (metres, at its distance),
# how bright, and how soon it fades from its middle. A small clear point; and round it a wide,
# faint bloom that swells on each blink, so that the blink reads on a phone. And the lamp's
# light on the ground at the pod's feet: a wide, low glow, cut by the ring's edge.
HALO = (0.9, 0.5, 4.0)
BLOOM = (3.0, 0.038, 8.0)
POOL = (6.0, 0.06, 2.5)
POOL_FLAT = 0.3                              # how much less high the glow at its feet is than wide


def _ball(stage, name, at, size, material, rings=16, flat=1.0):
    """A ball of `rings` rings, each of twice as many faces: round at its edge even when it is
    big in the frame, where the twenty faces of moon._bead would show their corners. `flat`
    makes it that much less high than wide."""
    n = 2 * rings
    corners = [(0.0, 0.0, 1.0)]
    for i in range(1, rings):
        a = math.pi * i / rings
        corners += [(math.sin(a) * math.cos(2.0 * math.pi * j / n), math.sin(a) * math.sin(2.0 * math.pi * j / n), math.cos(a)) for j in range(n)]
    corners.append((0.0, 0.0, -1.0))
    corners = np.array(corners)
    last = len(corners) - 1
    faces = [(0, 1 + j, 1 + (j + 1) % n) for j in range(n)]
    for i in range(rings - 2):
        for j in range(n):
            a, b = 1 + i * n + j, 1 + i * n + (j + 1) % n
            faces += [(a, a + n, b), (b, a + n, b + n)]
    faces += [(last, 1 + (rings - 2) * n + (j + 1) % n, 1 + (rings - 2) * n + j) for j in range(n)]
    shape = np.array([1.0, 1.0, flat])
    normals = corners / shape
    normals /= np.linalg.norm(normals, axis=1)[:, None]
    return stage.shape(name, corners * shape * size + np.asarray(at, float), np.array(faces), normals=normals, material=material)


def _halo(stage, name="pod_halo", how=HALO, flat=1.0):
    """A soft gold glow round the pod's lamp, for the camera alone: brightest in the middle and
    fading to nothing at its edge, added to what is behind it. It blinks with the lamp. Only
    the side of it towards the camera glows: the far side, seen through it, would be dimmed by
    the lamp's dark foot inside it."""
    import bpy
    from kit.stage import colour
    m = bpy.data.materials.get(name) or bpy.data.materials.new(name)
    m.cycles.emission_sampling = "NONE"
    tree = m.node_tree
    tree.nodes.clear()
    add, link = tree.nodes.new, tree.links.new
    edge = add("ShaderNodeLayerWeight")
    edge.inputs["Blend"].default_value = 0.5
    inside = add("ShaderNodeMath")
    inside.operation = "SUBTRACT"
    inside.inputs[0].default_value = 1.0
    link(edge.outputs["Facing"], inside.inputs[1])
    soft = add("ShaderNodeMath")
    soft.operation = "POWER"
    soft.inputs[1].default_value = how[2]
    link(inside.outputs["Value"], soft.inputs[0])
    side = add("ShaderNodeNewGeometry")
    front = add("ShaderNodeMath")
    front.operation = "SUBTRACT"
    front.inputs[0].default_value = 1.0
    link(side.outputs["Backfacing"], front.inputs[1])
    near = add("ShaderNodeMath")
    near.operation = "MULTIPLY"
    link(soft.outputs["Value"], near.inputs[0])
    link(front.outputs["Value"], near.inputs[1])
    glow = add("ShaderNodeEmission")
    glow.name = "Glow"
    glow.inputs["Color"].default_value = colour(world.GOLD)
    strength = add("ShaderNodeMath")
    strength.name = "Strength"
    strength.operation = "MULTIPLY"
    link(near.outputs["Value"], strength.inputs[0])
    link(strength.outputs["Value"], glow.inputs["Strength"])
    clear = add("ShaderNodeBsdfTransparent")
    both = add("ShaderNodeAddShader")
    link(clear.outputs["BSDF"], both.inputs[0])
    link(glow.outputs["Emission"], both.inputs[1])
    out = add("ShaderNodeOutputMaterial")
    link(both.outputs["Shader"], out.inputs["Surface"])
    lamp = _lamp_at()
    bead = _ball(stage, name, lamp, how[0], m, flat=flat)
    for how in ("visible_diffuse", "visible_glossy", "visible_shadow", "visible_transmission", "visible_volume_scatter"):
        setattr(bead, how, False)
    return bead


def _lamp_at():
    """Where the pod's gold lamp is, once the pod is moved: on top of its mast."""
    return _seen(POD_LAMP[0], POD_LAMP[1], POD_FAR)


POD_LAMP_ON = (0.22, 0.0, 4.26)              # where the lamp is on the pod (escape_pod.forma: pod_beacon_lamp)
BEACON = ("pod_beacon_mast", "pod_beacon_lamp", "pod_beacon_cage")
BEACON_DOWN = 0.85                           # the lamp on its mast lowered this far (the pod's own metres), to sit just over its top, as the drawing in S08 has it: so far off, the thin mast is not seen, and the lamp would float over the pod
POD_SIZE = 2.3                               # how much bigger the pod is made: at POD_FAR, with its lamp at POD_LAMP, its feet are then on the ring's edge
POD_FACING = 200.0                           # the bearing its hatch faces: towards the camera, a little to the right, so that its lit doorway shows


def _pod_feet():
    """Where the pod's feet are, and its heading, once it is moved so that its lamp is at
    _lamp_at()."""
    heading = 180.0 - POD_FACING
    h = math.radians(heading)
    x, y, z = (v * POD_SIZE for v in np.subtract(POD_LAMP_ON, (0.0, 0.0, BEACON_DOWN)))
    on = np.array([x * math.cos(h) - y * math.sin(h), x * math.sin(h) + y * math.cos(h), z])
    return _lamp_at() - on, heading


def _pod(stage):
    """The pod, brought up and made bigger until it stands on the ring's edge with its lamp
    where the frame wants it, its hatch open and its doorway lit; the glows round its lamp
    and at its feet put there."""
    import bpy
    feet, heading = _pod_feet()
    moon.pod_at(stage, tuple(feet), heading=heading, size=POD_SIZE)
    moon.pod_door(stage, 1.0)
    kept = stage.kept["set"]
    home = stage.kept.setdefault("beacon_home", {})
    for name, thing in kept["pod"].items():
        if name and name.split(".")[0] in BEACON:
            x, y, z = home.setdefault(name, tuple(thing.location))
            thing.location = (x, y, z - BEACON_DOWN)
    kept["green"].location = tuple(feet + np.array([0.0, 0.0, (4.3 - BEACON_DOWN) * POD_SIZE]))     # its light, with it
    for name, at in (("pod_halo", _lamp_at()), ("pod_bloom", _lamp_at()), ("pod_pool", feet)):
        bead = bpy.data.objects.get(name)
        if bead is not None:
            old = np.array([v.co for v in bead.data.vertices]).mean(axis=0)
            bead.location = tuple(at - old)


def dress(stage):
    import bpy
    stage.kept["helmet"] = props.helmet(stage)
    stage.kept["capsule"] = props.capsule(stage)
    crown = stage.kept["set"]["crown"]
    for name in RAILING:
        stage.hide(crown[name])
    for name in BEHIND:
        stage.hide(bpy.data.objects[name])
    stage.paint("dome_crown", RING, rough=0.55, metal=0.5)
    stage.kept["halo"] = _halo(stage)
    stage.kept["bloom"] = _halo(stage, "pod_bloom", BLOOM)
    stage.kept["pool"] = _halo(stage, "pod_pool", POOL, flat=POOL_FLAT)
    _sky(stage)
    _pod(stage)


def _redo(stage):
    _sky(stage)
    _pod(stage)


def _rim_on(stage):
    """What the rim light falls on, by Blender's light linking: him, and what he wears and holds.
    So he has a blue rim from the Earth, and the ring at the foot of the frame is not washed blue."""
    import bpy
    them = bpy.data.collections.get("rim_on") or bpy.data.collections.new("rim_on")
    things = [stage.pao] if stage.pao is not None else []
    for part in list(stage.kept["helmet"].values()) + list(stage.kept["capsule"].values()):
        if isinstance(part, bpy.types.Object) and part.type == "MESH":
            things.append(part)
    for thing in things:
        if them.objects.get(thing.name) is None:
            them.objects.link(thing)
    bpy.data.objects["Rim"].light_linking.receiver_collection = them


# ---------------------------------------------------------------- what he wears and holds

FOLLOW = 0.35                                # how much of his head's turning the helmet takes, as in S11


def _seat(stage, helmet, t):
    """The helmet as props.wear puts it on, but turning only FOLLOW of the way with his head: it
    sits on his shoulders, and his head turns inside it. Its hose is drawn again to where its
    collar now is."""
    props.wear(stage, helmet, on=1.0, t=t)
    head, body = props._np(stage.socket("head")), props._np(stage.socket("body"))
    rel = body[:3, :3].T @ head[:3, :3]
    angle = math.degrees(math.acos(max(-1.0, min(1.0, (np.trace(rel) - 1.0) / 2.0))))
    turn = np.eye(4)
    if angle > 1e-3:
        axis = np.array([rel[2, 1] - rel[1, 2], rel[0, 2] - rel[2, 0], rel[1, 0] - rel[0, 1]])
        turn[:3, :3] = body[:3, :3] @ props._about(axis, FOLLOW * angle)
    else:
        turn[:3, :3] = body[:3, :3]
    put = props._moved(*head[:3, 3]) @ turn @ props._moved(*props.SEAT)
    helmet["helmet"].matrix_world = props._matrix(put)
    pack = props._np(helmet["pack"].matrix_world)
    a = (pack @ np.r_[props.OUTLET, 1.0])[:3]
    b = (put @ np.r_[props.PORT, 1.0])[:3]
    stage.shape("helmet_hose", *props._tube(props._bezier(a, a + pack[:3, 2] * 0.12, b + put[:3, 1] * 0.14, b, 20), 0.022))


def _hug(stage, capsule):
    """The capsule at his chest, where carry(how="chest") has it when both paws are on it: kept
    there by his body, so that it stays put while his paws float off it and close round it again."""
    body = props._np(stage.socket("body"))
    put = body @ props._moved(0.0, -0.341, 0.5 - 0.3874) @ props._moved(0.0, 0.0, -props.GRIP)
    capsule["capsule"].matrix_world = props._matrix(put)
    stage.hide(capsule["capsule"], False)


GLOW = 1.8                                   # the seed: a green spark at his chest


def tick(stage, t):
    helmet, capsule = stage.kept["helmet"], stage.kept["capsule"]
    moon.iris(stage, 1.0)
    moon.lift(stage, 1.0)
    moon.beacons(stage, t, alive=0.0)
    moon.plumes(stage, t, pane=0.0)
    moon.alarm(stage, t, k=0.0)
    moon.pod_lamp(stage, t)
    import bpy
    lit = bpy.data.materials["pod_beacon_green"].node_tree.nodes["Glow"].inputs["Strength"].default_value / 60.0
    for name, how in (("pod_halo", HALO), ("pod_bloom", BLOOM), ("pod_pool", POOL)):
        bpy.data.materials[name].node_tree.nodes["Strength"].inputs[1].default_value = how[1] * 60.0 * lit
    _seat(stage, helmet, t)
    props.mirror(stage, helmet)
    props.visor(stage, helmet, k=1.0, text="O2 100")
    _hug(stage, capsule)
    props.frost(stage, capsule, k=0.0)
    props.readout(stage, capsule, k=1.0)
    props.glow(stage, capsule, k=GLOW)
    _rim_on(stage)
