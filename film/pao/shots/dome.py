"""The blast door grinds open on the dead dome; Pao waddles out, stares up at it, smells the grove and hurries off.

The film's wide shot, and its stakes: the dome is vast and dead, he is small and alone in it,
and a panel high in it is cracked and bleeding air (it bursts in S07). The camera is low in the
doorway, looking out and up. As the shot starts the door's leaf is swinging away out of the
right of the picture, and Pao is already out, small, waddling away from us down the last of the
ramp; he stops at its foot. The tree stands in the middle, the grove's pale stalks to its left,
the grey terraces to its right, stepping back in a cold violet-grey air, with shafts of the
Earth's light falling through the glass; and high on the right, from the first frame, the
cracked panel: a white star of cracks round a dark hole, in a ring of frost, with a white plume
streaming out of it away to the upper right. He looks up, and to his left, and his eyes and head
go slowly across the dome to his right; his arms lift a little from his sides, and sink again.
Then the smell: his head comes down, and his nose comes round to his left until we see it side
on, and sniffs, twice; and he hurries off to the left. As he goes the camera cranes up 1.5 m and
tilts up, leaving him below the picture, and ends on the dome with the panel in its upper right.

Two things are not as the cut has them. The cut has Pao small in the doorway, low in the left of
the picture, and the panel high in its right. The panel is high in the north-east of the dome,
43 degrees up from the door: no camera on the floor sees the doorway and the panel together, and
from out on the floor, looking back at the door, he would go off the wrong way for S04. So the
picture is the doorway's own view, with him small out on the floor in it. And the lens is 15 mm,
not 18: nothing longer holds him on the floor and the panel in one picture. The panel's frost
and cracks are drawn far larger than its pane, over its neighbours, so that they read on a
phone (as the director allows). No warm light: the lantern is out.
"""
import math

import numpy as np

from kit import acting, fx
from kit.panda import mf

from .. import moves, world
from ..sets import dome

FRAMES = 75
SET = "dome"
CUES = {"door": 0.000, "looks": 0.833, "smells": 1.875}
STILLS = (0.0, 0.833, 1.667, 2.125, 2.5, 3.083)      # the door; he stops; stares at the panel; sniffs, side on; goes; the panel
CELL = 3.2                                  # Pao is small in this picture: a coarser mesh will do

# ---------------------------------------------------------------- the camera

# Low in the doorway, just over the middle of the sill, looking out and up at the dome: Pao is
# a small figure out on the floor below us, the tree in the middle, the grove to the left and the
# cracked panel high on the right, all from the first frame. It holds, drifting a little, while
# he stares and smells; then, as he hurries off, it cranes up 1.5 m and tilts up, leaving him
# below it, and ends on the dome with the panel high in the right of the picture. Each is where the
# camera is, and which way it looks: degrees round from straight up the dome (minus is left),
# and up from level.
LENS = 15.0
HOLD = dict(at=(0.3, -40.3, 1.4), round_=-6.0, up=18.0)         # as the shot starts: the cracked panel clear of the top edge
DRIFT = dict(at=(0.3, -40.28, 1.52), round_=-6.3, up=18.6)      # where it has drifted to as he smells
RISE = dict(at=(0.3, -40.12, 2.9), round_=-9.0, up=23.5)        # and where it rises to, as he goes
RISES = (1.95, 1.1)                                             # when it starts to rise, and how long it takes


def camera(t):
    drift = fx.smooth(t, -0.6, RISES[0] + 0.8)
    rise = fx.smooth(t, *RISES)
    at, round_, up = (tuple(fx.mix(fx.mix(a, b, drift), c, rise) for a, b, c in zip(HOLD["at"], DRIFT["at"], RISE["at"])),
                      *(fx.mix(fx.mix(HOLD[k], DRIFT[k], drift), RISE[k], rise) for k in ("round_", "up")))
    a, b = math.radians(round_), math.radians(up)
    ahead = (math.sin(a) * math.cos(b), math.cos(a) * math.cos(b), math.sin(b))
    return dict(at=at, look=tuple(p + 10.0 * q for p, q in zip(at, ahead)), lens=LENS)


# ---------------------------------------------------------------- Pao

STEP = acting.STEP * moves.METRE           # one step of his waddle, in metres
RAMP_TOP = world.DOOR[1] + 1.4             # the door's landing ends here, and its ramp starts down (props/door.forma)
RAMP_FOOT = RAMP_TOP + 5.5                 # and is down on the forecourt's floor here


def _height(x, y):
    """How high the ground is under a place: the door's landing and its ramp (3.4 m wide), and
    the forecourt's floor beyond them and beside them."""
    if abs(x) < 1.7 and y < RAMP_FOOT:
        return 1.0 - max(0.0, y - RAMP_TOP) / 5.5
    return dome.ground(x, y)


STOP = (0.35, -32.85)                       # where he stops: on the floor at the ramp's foot, 7.5 m out from the camera
STOPS = CUES["looks"]                       # when: with both feet down, as he looks up
IN = 22                                     # he comes down the ramp's middle, and stops after a whole number of steps
OUT_FROM = (STOP[0], STOP[1] - IN * STEP)
IN_SPEED, IN_EASES = 0.8, 0.45
# When he set off from the top of the ramp, before the shot began, to stop on STOPS: the time
# moves.walk takes to cover the way, easing in and out.
OUT_STARTS = STOPS - ((IN * STEP + IN_SPEED * IN_EASES / 2) / IN_SPEED + IN_EASES / 2)
OFF_STARTS = 2.2                            # when he sets off again, at a hurry
SNIFFS = (1.98, 2.1)                        # and his two sniffs before that, his nose to the left, side on to us
TO_SMELL = (-14.0, -31.0, 2.4)              # where he turns his nose to: to his left, where the smell comes along the valley from the grove


def _bend(a, b, c, n=14):
    """A smooth way from a, towards b, to c: `n` places on a curve, so that he turns as he goes
    rather than at corners."""
    return [tuple((1 - s) ** 2 * p + 2 * (1 - s) * s * q + s * s * r for p, q, r in zip(a, b, c)) for s in np.linspace(0.0, 1.0, n)]


# And off: to the left along the floor at the ramp's foot, and round towards the grove.
OFF = _bend(STOP, (STOP[0] - 1.5, STOP[1] + 0.25), (STOP[0] - 3.0, STOP[1] + 2.0))


def _path(points):
    return [(x, y, _height(x, y)) for x, y in points]


def _walking(points, t, **how):
    pose = moves.walk(_path(points), t, **how)
    pose.pop("far")
    pose.pop("walking")
    return pose


def act(t):
    """Waddling down the ramp, away from us, and stopped at its foot; his head tipped right
    back, staring up at the dome from his left across to the cracked panel on his right, his
    ears swinging, his arms lifting a little from his sides and sinking again; the smell: his
    head comes down, his nose lifts and turns to his left, side on to us, and sniffs, twice; and
    off to the left at a hurry."""
    looks, smells = CUES["looks"], CUES["smells"]
    calm = moves.alive(t, seed=3)
    # Down the ramp and stopped at its foot; then off again, faster, and livelier.
    if t < OFF_STARTS:
        walk = _walking([OUT_FROM, STOP], t, starts=OUT_STARTS, speed=IN_SPEED, eases=IN_EASES, lively=1.1)
    else:
        walk = _walking(OFF, t, starts=OFF_STARTS, speed=1.6, eases=0.15, lively=1.4)
    # Standing: what the waddle left his feet doing, with the rest of him at rest.
    still = dict(walk, rock=calm["rock"], head_tilt=calm["head_tilt"], twist=0.0, bow=0.0, crouch=0.0, plump=0.0,
                 head_nod=0.0, arm_l=mf.arm(4, 6, 0, 8), arm_r=mf.arm(4, 6, 0, 8))
    standing = fx.smooth(t, STOPS - 0.12, 0.3) * (1.0 - fx.smooth(t, OFF_STARTS - 0.05, 0.2))
    pose = acting.blend(walk, still, standing)
    pose["breath"] = calm["breath"]
    pose["eyes"] = mf.lids(max(calm["eyes"][0][0], mf.blink(t, 1.45)), 0.0)        # and one slow blink as he stares

    # The look up: a dip, then his head goes back, past where it stops, and settles; and his
    # look goes on up the tree and across to his right, to the cracked panel, his head tipping
    # further back as it turns, until we see his nose side on, pointing up at it. (Tipped right
    # back while square to us, his head showed us its ears as a face.) Seen from behind, a look up
    # is told by all of him: he leans back on his heels, and his ears swing back (their springs
    # add the swing). His arms lift a little from his sides after his head has gone back, as if
    # the size of it all pushed them, and sink again, one and then the other, as he takes it in.
    dip = mf.bump(t, looks - 0.12, 0.2)
    back = fx.smooth(t, looks, 0.32) + 0.12 * mf.settle(t, looks + 0.3, 1.6, 4.0)
    down = fx.smooth(t, smells - 0.12, 0.2)                  # out of it as the smell reaches him
    up = back * (1.0 - down)
    sweep = fx.smooth(t, looks + 0.3, 0.6)
    pose["head_nod"] = pose.get("head_nod", 0.0) + 5.0 * dip - (26.0 + 22.0 * sweep) * up
    pose["crouch"] = pose.get("crouch", 0.0) + 3.0 * dip
    pose["bow"] = pose.get("bow", 0.0) - 10.0 * up
    pose["breath"] = pose["breath"] + 0.6 * up                # a great breath in, as he takes it in
    for key, late in (("arm_l", 0.0), ("arm_r", 0.09)):
        lifts = fx.smooth(t, looks + 0.15 + late, 0.35) * (1.0 - fx.smooth(t, smells - 0.1 + late, 0.25))
        sinks = 1.0 - 0.35 * fx.smooth(t, looks + 0.6 + late, 0.55)
        pose[key] = tuple(a + b * lifts * sinks for a, b in zip(pose[key], (12.0, -10.0, 0.0, 4.0, 0.0)))
    # His weight goes back on his heels: one foot steps back a little to take it, and forward
    # again when the smell takes him. It is lifted each time, so that it does not slide.
    foot = list(pose["foot_r"])
    foot[2] -= 7.0 * fx.smooth(t, looks + 0.02, 0.2) * (1.0 - fx.smooth(t, smells, 0.25))
    foot[1] += 8.0 * (mf.bump(t, looks + 0.02, 0.2) + mf.bump(t, smells, 0.25))
    pose["foot_r"] = tuple(foot)
    # Taking it in: his eyes go first, and after them his head and shoulders.
    pose["head_yaw"] = pose.get("head_yaw", 0.0) + (6.0 - 68.0 * sweep) * up
    pose["twist"] = pose.get("twist", 0.0) + (2.0 - 24.0 * sweep) * up
    pose["look"] = ((0.1 - 0.8 * fx.smooth(t, looks + 0.24, 0.55)) * up, 0.8 * up)
    pose = moves.face(pose, "awe", up)

    # The smell: his head comes down, and his nose lifts and turns to his left, where the smell
    # comes from, until we see it side on; it sniffs, twice; his shoulders follow it, and then
    # all of him, and as his body comes round his head comes back to the middle.
    sniffs = fx.smooth(t, smells, 0.1) * (1.0 - fx.smooth(t, OFF_STARTS - 0.1, 0.2))
    pose["head_nod"] += -12.0 * sniffs - 7.0 * sum(mf.bump(t, s, 0.12) for s in SNIFFS)
    pricked = fx.smooth(t, smells, 0.15)
    pose = moves.face(pose, "hungry", pricked * 0.8)
    pose["mouth"] = max(pose.get("mouth", 0.0), 0.08 * sniffs)
    body = fx.smooth(t, OFF_STARTS - 0.1, 0.3)
    aim = moves.look_at(dict(pose, at=_path([STOP])[0], heading=180.0), TO_SMELL, head=1.0, most=(62.0, 30.0))
    turn = fx.smooth(t, smells + 0.03, 0.16) * (1.0 - body)
    pose["head_yaw"] += (aim["head_yaw"] - pose["head_yaw"]) * turn
    pose["twist"] += 26.0 * fx.smooth(t, smells + 0.08, 0.18) * (1.0 - body)
    pose["look"] = fx.mix(pose.get("look", (0.0, 0.0)), (aim["look"][0], aim["look"][1] + 0.4), fx.smooth(t, smells + 0.04, 0.08) * (1.0 - body))
    # A crouch, as he gathers himself to go; and he turns to the way he is going.
    pose["crouch"] += 6.0 * mf.bump(t, OFF_STARTS - 0.18, 0.32)
    pose["heading"] = moves.turned(180.0, walk["heading"] if t >= OFF_STARTS else acting.heading_to(*_path(OFF)[:2]), body)
    # His ears: back as his head goes back, and swinging; then up and forward at the smell.
    ears = 6.0 * up - 10.0 * pricked
    pose["ears"] = ((ears, 0.7 * ears), (ears, 0.7 * ears))
    return pose


# ---------------------------------------------------------------- the door

def _door(t):
    """How far open the blast door is (dome.door): the last of its swing, slowing as it goes,
    and a little shudder as it comes against its stop."""
    u = min(1.0, max(0.0, t / 0.78))
    k = 0.58 + 0.42 * (1.0 - (1.0 - u) ** 2)
    return k - 0.006 * abs(mf.settle(t, 0.78, 7.0, 7.0))


# ---------------------------------------------------------------- the cracked pane

GIVES = (-0.5, -2.2)                        # where the pane gave: across and up from its middle, in metres (low on it, away from the tree as the door sees it)
FROST = 8.0                                 # how far its cracks reach from there, as a rule: over the panes round it, so that they read 66 m off
HOLE = 1.1                                  # how far the hole reaches: no glass in it, and the sky shows
RAYS = 12                                   # how many cracks run out from it
WIDE = 0.9                                  # how wide a crack is where it starts: wide enough to show from the floor
CRACK_GLOWS = 0.6                           # how brightly the cracks catch the Earth's light: grey on the frost, white on the dark sky
# How far from the dome's middle the frost lies. The ribs are 47.8 to 48.2 m out, and the
# crown's cap 47.7: the frost is in front of them all, as if it had grown over the steel too.
# Behind the ribs, the crowd of them that meets at the crown crossed the star, and no one could
# have told the cracks from the steel.
ON = 47.6
FROST_GLOWS = 1.1                           # how brightly the frost shows: it catches the Earth's light
PUFF = 0.012                                # one more puff of mist out of the hole so often
PLUME_GLOWS = 5.0                           # how brightly the plume shows: the brightest thing in the picture
SHAFT = 0.08                                # and the Earth's light falling in through the hole, which lights the mist
SHAFT_HUE = "#cfdcff"                       # paler than the Earthlight itself: in mist a beam looks white


def _pane(stage):
    """The pane that fails (world.CRACK), as the set has it: its middle, the way into the dome
    from it, and two ways along it, across (level) and up (towards the crown)."""
    pane = stage.kept["set"]["shell"][world.CRACK]
    pts = np.array([list(pane.matrix_world @ v.co) for v in pane.data.vertices])
    middle = pts.mean(axis=0)
    inward = -middle / np.linalg.norm(middle)               # the dome is a ball round the middle of its floor
    across = np.cross(inward, (0.0, 0.0, 1.0))
    across /= np.linalg.norm(across)
    up = np.cross(across, inward)
    hit = middle + GIVES[0] * across + GIVES[1] * up
    return dict(middle=middle, hit=hit, inward=inward, across=across, up=up)


def _on_glass(frame, flat, far=ON):
    """Places given across and up from where the pane gave (n, 2), on the dome's glass, `far`
    from its middle."""
    p = frame["hit"][None, :] + flat[:, :1] * frame["across"][None, :] + flat[:, 1:] * frame["up"][None, :]
    return p * (far / np.linalg.norm(p, axis=1, keepdims=True))


def _wobble(a, seed, much):
    """A ragged edge: a number for each angle (radians) that wanders about 1."""
    rng = np.random.default_rng(seed)
    out = np.ones_like(a)
    for n in (3, 5, 8, 13, 21):
        out += much / n ** 0.6 * np.sin(n * a + rng.uniform(0.0, 2 * math.pi))
    return out


def _star(seed=7):
    """The cracks, as segments across and up from where the pane gave: (from, to, how wide).
    A star of rays, nearly straight, from the hole out past the frost, now and then branching,
    and rings that join one ray to the next, as glass breaks: a spider's web."""
    rng = np.random.default_rng(seed)
    scale = FROST / 5.4                                     # it was drawn at 5.4 m, and grown since
    out, rays, ways = [], [], []
    for i in range(RAYS):
        a = 2 * math.pi * (i + rng.uniform(-0.3, 0.3)) / RAYS
        way = np.array([math.cos(a), math.sin(a)])
        ways.append(a)
        p = way * HOLE * rng.uniform(0.7, 0.95)
        line = [p.copy()]
        reach = FROST * rng.uniform(0.8, 1.15)
        while np.linalg.norm(p) < reach:
            way = way + rng.normal(0.0, 0.1, 2)
            way /= np.linalg.norm(way)
            q = p + way * rng.uniform(0.35, 0.7) * scale
            wide = WIDE * max(0.3, 1.0 - 0.8 * np.linalg.norm(p) / FROST)
            out.append((p, q, wide))
            if rng.uniform() < 0.2 and np.linalg.norm(p) > 1.2 * scale:          # a short branch
                turn = rng.choice([-1, 1]) * rng.uniform(0.4, 0.8)
                c, s = math.cos(turn), math.sin(turn)
                b = np.array([c * way[0] - s * way[1], s * way[0] + c * way[1]])
                out.append((q, q + b * rng.uniform(0.6, 1.2) * scale, 0.6 * wide))
            line.append(q)
            p = q
        rays.append(np.array(line))
    for r in np.array((1.4, 2.3, 3.3, 4.3)) * scale:
        for i in range(RAYS):
            ends = []
            for line in (rays[i], rays[(i + 1) % RAYS]):
                d = np.linalg.norm(line, axis=1)
                j = int(np.argmin(np.abs(d - r * rng.uniform(0.9, 1.1))))
                ends.append(line[j])
            if rng.uniform() > 0.7:
                continue
            mid = 0.5 * (ends[0] + ends[1]) * rng.uniform(1.0, 1.08)
            wide = WIDE * 0.5 * max(0.4, 1.0 - 0.6 * r / FROST)
            out += [(ends[0], mid, wide), (mid, ends[1], wide)]
    return out, np.array(ways)


def _frost_shape(ways, seed=11, round_=120, rings=12):
    """The frost round the hole, as a ring on the glass: ragged inside, where the hole is, and
    out along the cracks, where it grows furthest. Gives its places across and up (n, 2), its
    triangles, and how thick it is at each place (0 at its edge)."""
    a = np.linspace(0.0, 2 * math.pi, round_, endpoint=False)
    inner = HOLE * _wobble(a, seed, 0.35)
    fingers = sum(np.exp(-((((a - w) + math.pi) % (2 * math.pi) - math.pi) / 0.09) ** 2) for w in ways)
    outer = FROST * (0.55 * _wobble(a, seed + 1, 0.3) + 0.22 * fingers)
    s = np.linspace(0.0, 1.0, rings)
    r = inner[None, :] + (outer - inner)[None, :] * s[:, None]
    flat = np.stack([r * np.cos(a)[None, :], r * np.sin(a)[None, :]], axis=2).reshape(-1, 2)
    thick = np.repeat((1.0 - s) ** 0.8, round_)
    i, j = np.meshgrid(np.arange(rings - 1), np.arange(round_), indexing="ij")
    k, k2 = (i * round_ + j).ravel(), (i * round_ + (j + 1) % round_).ravel()
    tris = np.concatenate([np.stack([k, k2, k + round_], 1), np.stack([k2, k2 + round_, k + round_], 1)])
    return flat, tris, thick


def _frost_material(stage):
    """Frost on the glass: white, crazed, thick by the hole and thinning to nothing; it glows a
    little, as frost does in the Earth's light, so that it shows against the dark sky."""
    import bpy
    from kit.stage import colour
    m = bpy.data.materials.new("dome_crack_frost")
    tree = m.node_tree
    tree.nodes.clear()
    new, link = tree.nodes.new, tree.links.new
    out = new("ShaderNodeOutputMaterial")
    k = new("ShaderNodeAttribute")
    k.attribute_name = "frost_k"
    where = new("ShaderNodeTexCoord")
    crazed = new("ShaderNodeTexVoronoi")                     # the crystals
    crazed.feature = "DISTANCE_TO_EDGE"
    crazed.inputs["Scale"].default_value = 2.5
    link(where.outputs["Object"], crazed.inputs["Vector"])
    lines = new("ShaderNodeMapRange")
    lines.inputs["From Min"].default_value, lines.inputs["From Max"].default_value = 0.0, 0.08
    lines.inputs["To Min"].default_value, lines.inputs["To Max"].default_value = 1.0, 0.6
    link(crazed.outputs["Distance"], lines.inputs["Value"])
    patchy = new("ShaderNodeTexNoise")
    patchy.inputs["Scale"].default_value = 0.6
    patchy.inputs["Detail"].default_value = 4.0
    link(where.outputs["Object"], patchy.inputs["Vector"])
    patches = new("ShaderNodeMapRange")                      # thicker here, thinner there, but nowhere bare
    patches.inputs["From Min"].default_value, patches.inputs["From Max"].default_value = 0.3, 0.7
    patches.inputs["To Min"].default_value, patches.inputs["To Max"].default_value = 0.5, 1.0
    link(patchy.outputs["Factor"], patches.inputs["Value"])
    both = new("ShaderNodeMath")
    both.operation = "MULTIPLY"
    link(lines.outputs["Result"], both.inputs[0])
    link(patches.outputs["Result"], both.inputs[1])
    much = new("ShaderNodeMath")
    much.operation = "MULTIPLY"
    much.use_clamp = True
    link(both.outputs["Value"], much.inputs[0])
    link(k.outputs["Fac"], much.inputs[1])
    more = new("ShaderNodeMath")
    more.operation = "MULTIPLY"
    more.use_clamp = True
    more.inputs[1].default_value = 3.0
    link(much.outputs["Value"], more.inputs[0])
    white = new("ShaderNodeBsdfDiffuse")
    white.inputs["Color"].default_value = colour(world.FROST)
    glow = new("ShaderNodeEmission")
    glow.name = "Glow"
    glow.inputs["Color"].default_value = colour(world.FROST)
    glow.inputs["Strength"].default_value = FROST_GLOWS
    lit = new("ShaderNodeAddShader")
    link(white.outputs["BSDF"], lit.inputs[0])
    link(glow.outputs["Emission"], lit.inputs[1])
    mix = new("ShaderNodeMixShader")
    link(more.outputs["Value"], mix.inputs["Factor"])
    link(new("ShaderNodeBsdfTransparent").outputs["BSDF"], mix.inputs[1])
    link(lit.outputs["Shader"], mix.inputs[2])
    link(mix.outputs["Shader"], out.inputs["Surface"])
    return m


def _mist_material(stage, name, glows):
    """The plume's material: each puff is a square that faces the camera, white and soft, clear
    at its torn edge ("mist_u" and "mist_v" say where in the square a point is), as thick as
    "mist_k" says, and glowing: nothing lights it out there but the Earth."""
    import bpy
    m = bpy.data.materials.new(name)
    tree = m.node_tree
    tree.nodes.clear()
    new, link = tree.nodes.new, tree.links.new
    out = new("ShaderNodeOutputMaterial")
    u, v, k = (new("ShaderNodeAttribute") for _ in range(3))
    u.attribute_name, v.attribute_name, k.attribute_name = "mist_u", "mist_v", "mist_k"
    both = new("ShaderNodeCombineXYZ")
    link(u.outputs["Fac"], both.inputs["X"])
    link(v.outputs["Fac"], both.inputs["Y"])
    far = new("ShaderNodeVectorMath")
    far.operation = "LENGTH"
    link(both.outputs["Vector"], far.inputs[0])
    wisps = new("ShaderNodeTexNoise")
    wisps.inputs["Scale"].default_value = 2.2
    wisps.inputs["Detail"].default_value = 3.0
    link(both.outputs["Vector"], wisps.inputs["Vector"])
    torn = new("ShaderNodeMath")
    torn.operation = "MULTIPLY_ADD"
    torn.inputs[1].default_value = 0.6
    link(wisps.outputs["Factor"], torn.inputs[0])
    link(far.outputs["Value"], torn.inputs[2])
    soft = new("ShaderNodeMapRange")
    soft.interpolation_type = "SMOOTHSTEP"
    soft.inputs["From Min"].default_value, soft.inputs["From Max"].default_value = 1.25, 0.35
    link(torn.outputs["Value"], soft.inputs["Value"])
    much = new("ShaderNodeMath")
    much.operation = "MULTIPLY"
    link(soft.outputs["Result"], much.inputs[0])
    link(k.outputs["Fac"], much.inputs[1])
    white = new("ShaderNodeBsdfDiffuse")
    white.inputs["Color"].default_value = (0.85, 0.88, 0.92, 1.0)
    glow = new("ShaderNodeEmission")
    glow.name = "Glow"
    glow.inputs["Color"].default_value = (0.86, 0.91, 1.0, 1.0)
    glow.inputs["Strength"].default_value = glows
    lit = new("ShaderNodeAddShader")
    link(white.outputs["BSDF"], lit.inputs[0])
    link(glow.outputs["Emission"], lit.inputs[1])
    mix = new("ShaderNodeMixShader")
    link(much.outputs["Value"], mix.inputs["Factor"])
    link(new("ShaderNodeBsdfTransparent").outputs["BSDF"], mix.inputs[1])
    link(lit.outputs["Shader"], mix.inputs[2])
    link(mix.outputs["Shader"], out.inputs["Surface"])
    return m


def _jets(frame, seed=29, table=240):
    """The air as it leaves by the hole: white puffs, born in the hole one every PUFF seconds,
    thrown out, and down the dome away from its crown, which from the door is away to our
    right; slowing, swelling and gone. Each is like one of the `table` that follow."""
    rng = np.random.default_rng(seed)
    a = rng.uniform(0.0, 2 * math.pi, table)
    r = HOLE * 0.6 * np.sqrt(rng.uniform(0.0, 1.0, table))
    start = _on_glass(frame, np.stack([r * np.cos(a), r * np.sin(a)], axis=1), far=world.DOME + 0.1)
    out = -frame["inward"]
    # A tight jet, so that it trails as a plume rather than spreading as a cloud; and a long one,
    # hugging the glass, so that most of it lies beyond the frost, which hides its root.
    throw = out[None, :] * rng.uniform(7.0, 9.0, (table, 1)) - frame["up"][None, :] * rng.uniform(5.0, 8.0, (table, 1)) \
        - frame["across"][None, :] * rng.uniform(12.0, 15.0, (table, 1)) + rng.normal(0.0, 0.6, (table, 3))
    return dict(start=start, throw=throw, takes=rng.uniform(3.0, 4.0, table), size=rng.uniform(0.4, 0.6, table), grow=rng.uniform(3.0, 5.0, table),
                thick=rng.uniform(0.5, 0.8, table))


def _streaks(stage, name, at, size, way, long_, thick):
    """Puffs as soft squares facing the camera, each drawn out `long_` times along the way it
    goes, as the camera sees it."""
    eye = stage.eye.matrix_world
    right = np.array(eye.col[0][:3])
    up = np.array(eye.col[1][:3])
    flat = np.stack([way @ right, way @ up], axis=1)
    flat /= np.maximum(np.linalg.norm(flat, axis=1, keepdims=True), 1e-6)
    along = flat[:, :1] * right + flat[:, 1:] * up
    across = -flat[:, 1:] * right + flat[:, :1] * up
    long_ = np.broadcast_to(np.asarray(long_, float), (len(at),))
    corner = np.array([[-1, -1], [1, -1], [1, 1], [-1, 1]], float)
    places = at[:, None, :] + size[:, None, None] * (corner[None, :, :1] * along[:, None, :] * long_[:, None, None] + corner[None, :, 1:] * across[:, None, :])
    n = len(at)
    tris = (np.arange(n)[:, None, None] * 4 + np.array([[0, 1, 2], [0, 2, 3]])[None]).reshape(-1, 3)
    stage.shape(name, places.reshape(-1, 3), tris, more={"mist_u": np.tile(corner[:, 0], n), "mist_v": np.tile(corner[:, 1], n), "mist_k": np.repeat(thick, 4)})


def _plume(stage, t):
    """The plume, as it is at `t`: it has been streaming out for a long time, and goes on."""
    j = stage.kept["jets"]
    table = len(j["takes"])
    now = t + 100.0                                         # puffs born long before the shot
    first = int(math.floor((now - j["takes"].max()) / PUFF))
    born = np.arange(first, int(math.floor(now / PUFF)) + 1)
    which, age = born % table, now - PUFF * born
    alive = (age >= 0) & (age < j["takes"][which])
    which, age = which[alive], age[alive]
    u = age / j["takes"][which]
    gone = (1.0 - np.exp(-1.1 * age)) / 1.1                  # thrown hard, and slowed as it spreads
    at = j["start"][which] + j["throw"][which] * gone[:, None]
    size = j["size"][which] * (1.0 + j["grow"][which] * u)
    # Thin over the hole itself, so that the dark of it, and the cracks round it, still show.
    thick = j["thick"][which] * np.clip(age / 0.12, 0.0, 1.0) ** 2 * (1.0 - u) ** 1.3
    _streaks(stage, "DomePlume", at, size, j["throw"][which], 1.0 + 1.2 * (1.0 - u), thick)


def _crack(stage):
    """The cracked pane: frost, the star of cracks over it, and the plume's material."""
    frame = _pane(stage)
    lines, ways = _star()
    flat, tris, thick = _frost_shape(ways)
    frost = stage.shape("DomeFrost", _on_glass(frame, flat), tris, more={"frost_k": thick}, material=_frost_material(stage))
    corners, faces = [], []
    for p, q, wide in lines:
        way = (q - p) / max(1e-9, np.linalg.norm(q - p))
        side = np.array([-way[1], way[0]]) * wide / 2
        n = len(corners)
        corners += [p - side, q - side, q + side, p + side]
        faces += [(n, n + 1, n + 2), (n, n + 2, n + 3)]
    lines = stage.glow("dome_crack_lines", "#cdd5e2", CRACK_GLOWS, lights=False)
    cracks = stage.shape("DomeCracks", _on_glass(frame, np.array(corners), far=ON - 0.03), np.array(faces), material=lines)
    plume = stage.shape("DomePlume", np.zeros((3, 3)), np.array([[0, 1, 2]]), material=_mist_material(stage, "dome_plume", PLUME_GLOWS))
    for thing in (frost, cracks, plume):
        thing.visible_shadow = False
    # The Earth's light, falling in through the hole the way the set's Earthfill comes (from
    # high, a little towards the door), where the mist leaking in shows it.
    down = -np.array((0.15, -0.25, 1.0)) / np.linalg.norm((0.15, -0.25, 1.0))
    start = frame["hit"] * (ON - 0.3) / np.linalg.norm(frame["hit"])
    stage.shaft("DomeCrackShaft", at=tuple(start), look=tuple(start + 18.0 * down), wide=12.0, hue=SHAFT_HUE, strength=SHAFT, narrow=2.0 * HOLE)
    stage.kept["jets"] = _jets(frame)
    stage.kept["pane"] = frame


# ---------------------------------------------------------------- dust in the doorway

MOTES = 420
MOTE_BOX = ((-2.6, -40.0, 0.4), (3.2, -33.6, 4.6))        # the air before us, over the landing and the ramp
MOTE_HUE = "#b4b8c0"                                        # grey dust, in a cold light
SIFT = 70                                                   # and what the door shakes down from over itself


def _glints(stage, name, hue):
    """Dust's material: lit, a mote shines (more when the light is behind it, as dust in a beam
    does); in the dark it is not there."""
    import bpy
    from kit.stage import colour
    m = bpy.data.materials.new(name)
    tree = m.node_tree
    tree.nodes.clear()
    new, link = tree.nodes.new, tree.links.new
    out = new("ShaderNodeOutputMaterial")
    through = new("ShaderNodeBsdfTranslucent")
    through.inputs["Color"].default_value = colour(hue)
    face = new("ShaderNodeBsdfDiffuse")
    face.inputs["Color"].default_value = colour(hue)
    lit = new("ShaderNodeAddShader")
    link(through.outputs["BSDF"], lit.inputs[0])
    link(face.outputs["BSDF"], lit.inputs[1])
    both = new("ShaderNodeAddShader")
    link(new("ShaderNodeBsdfTransparent").outputs["BSDF"], both.inputs[0])
    link(lit.outputs["Shader"], both.inputs[1])
    link(both.outputs["Shader"], out.inputs["Surface"])
    return m


def _dust(stage, t):
    places, sizes = fx.hang(MOTES, 17, MOTE_BOX[0], MOTE_BOX[1], t, speed=0.03, size=(0.003, 0.008))
    # What the door shakes loose from the top of its frame: it falls as the door grinds, slowly.
    rng = np.random.default_rng(19)
    start = np.c_[rng.uniform(-1.2, 1.4, SIFT), rng.uniform(-40.1, -39.7, SIFT), np.full(SIFT, 4.15)]
    late = rng.uniform(0.0, 0.7, SIFT)
    age = np.clip(t + 0.3 - late, 0.0, None)
    fall = start + np.c_[0.04 * np.sin(3.0 * age + late * 9.0), 0.05 * age, -0.5 * fx.MOON * age ** 2 - 0.2 * age]
    there = (t + 0.3 >= late) & (fall[:, 2] > 1.02)
    places = np.vstack([places, fall[there]])
    sizes = np.concatenate([sizes, rng.uniform(0.004, 0.01, SIFT)[there]])
    eye = np.array(stage.eye.matrix_world.translation)
    far = np.linalg.norm(places - eye, axis=1)
    keep = far > 0.6
    stage.motes("DomeDust", places[keep], sizes[keep] * np.clip((far[keep] - 0.6) / 1.0, 0.0, 1.0), material=stage.kept["glints"])


# ---------------------------------------------------------------- what the shot adds, and what moves

RIM = 320.0                                 # watts of the Earth's cold light, from ahead of him, to edge him against the floor
FILL = 140.0                                # and of the light the sunlit valley throws back, from his left, on the face he turns to the smell
FILL_HUE = "#c9d4ea"                        # cold, as all the light in here is


AIR = dict(hue="#47465a", start=6.0, depth=80.0, thick=0.6)      # thicker than the set's: the dome steps back in layers
# Shafts of the Earth's light, falling through the glass from high, a little towards the door
# (as the set's Earthfill comes), where the dome's thin air shows them: where each lands on the
# floor, how wide it is there, and how bright.
SHAFTS = (((-5.5, -19.0), 6.0, 0.07), ((6.0, -13.0), 7.0, 0.06), ((-1.8, -25.5), 4.5, 0.05))
FALLS = np.array((-0.15, 0.25, -1.0)) / np.linalg.norm((-0.15, 0.25, -1.0))


def _shafts(stage):
    for i, ((x, y), wide, strength) in enumerate(SHAFTS):
        land = np.array((x, y, 0.0))
        # Back up along the beam to the glass.
        k = np.linspace(0.0, 80.0, 801)
        up = land[None, :] - k[:, None] * FALLS[None, :]
        top = up[int(np.argmax(np.linalg.norm(up, axis=1) > world.DOME - 0.6)) - 1]
        stage.shaft("DomeShaft%d" % i, at=tuple(top), look=tuple(land), wide=wide, hue=SHAFT_HUE, strength=strength, narrow=0.45 * wide)


def dress(stage):
    stage.air(**AIR)
    _crack(stage)
    _shafts(stage)
    stage.kept["glints"] = _glints(stage, "dome_dust", MOTE_HUE)
    stage.motes("DomeDust", np.zeros((1, 3)), 0.001, material=stage.kept["glints"])
    # From behind he is a small dark shape on the grey floor: a cold light from out in the dome,
    # high and to the right, edges his ears and shoulders.
    head = (STOP[0], STOP[1], _height(*STOP) + 0.8)
    stage.kept["rim"] = stage.spot(at=(2.2, -29.5, 3.4), look=(head[0] - 0.1, head[1], head[2]), strength=RIM, colour=world.EARTHLIGHT, cone=26.0,
                                   edge=0.6, size=0.4, name="DomeRim")
    # When he turns his nose to the smell, his face is turned to the valley on his left, where
    # the low sun lies on the floor: a soft cold light from there shows it, and his snout.
    stage.kept["fill"] = stage.spot(at=(-2.5, -31.0, 2.3), look=head, strength=FILL, colour=FILL_HUE, cone=34.0, edge=0.8, size=0.9, name="DomeFill")


def tick(stage, t):
    dome.door(stage, _door(t))
    dome.lantern(stage, 0.0)                # out: no gold before the lantern blinks on in S04
    _plume(stage, t)
    _dust(stage, t)
