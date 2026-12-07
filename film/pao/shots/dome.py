"""The blast door grinds open on the dead dome; Pao waddles out, stares up at it, smells the grove and hurries off.

The film's wide shot, and its stakes: everything in here is dead, and it is leaking. It starts
low in the vault's dark mouth, behind Pao, with the doorway a frame of grey light and the door's
leaf still swinging back at its right: he is a small black-and-white shape in the gap. As he
waddles out on to the top of the ramp the camera goes after him to the doorway and cranes up
1.45 m, tilting up and turning a little to the left, so that the dome rises over him: the tree
right of the middle, the pale grove left of it, and high in the glass at the upper right the
cracked panel, a dark star in a ring of frost, trailing a white plume.

Two things are not as the cut has them. The cut puts the door low in the left of the picture
as well as the panel high in its right; with the panel high in the north-east of the dome, no
camera on the floor sees both, so the doorway is the frame the shot starts in instead. And the
lens is 13 mm, not 18: nothing longer holds Pao on the ramp and the panel, 42 degrees up, in one
picture. The panel's frost and cracks are drawn far larger than its pane, over its neighbours,
so that they read on a phone (as the director allows). No warm light: the lantern is out.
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
STILLS = (0.0, 0.833, 1.375, 1.875, 2.25, 3.083)
CELL = 3.2                                  # Pao is small in this picture: a coarser mesh will do

# ---------------------------------------------------------------- the camera

# From low in the vault's mouth, behind Pao, out to the doorway and up 1.45 m, turning up and
# to the left as it goes: at the end the panel is in the upper right third. Each is where the
# camera is, and which way it looks: degrees round from straight up the dome (minus is left),
# and up from level.
LOW = dict(at=(0.4, -41.7, 1.35), round_=-4.0, up=2.0)
HIGH = dict(at=(0.4, -40.55, 2.8), round_=-22.0, up=18.0)
LENS = 13.0


def camera(t):
    rise = fx.smooth(t, 0.0, FRAMES / 24.0)                 # the crane, all through the shot
    turn = fx.smooth(t, 0.4, 1.6)                           # the turn to the left is over before he sets off, so that he goes off to the left
    tilt = fx.smooth(t, 0.5, FRAMES / 24.0 - 0.5)           # and the tilt up follows his look up, and goes on to the panel
    at = fx.mix(LOW["at"], HIGH["at"], rise)
    a, b = math.radians(fx.mix(LOW["round_"], HIGH["round_"], turn)), math.radians(fx.mix(LOW["up"], HIGH["up"], tilt))
    ahead = (math.sin(a) * math.cos(b), math.cos(a) * math.cos(b), math.sin(b))
    return dict(at=at, look=tuple(p + 10.0 * q for p, q in zip(at, ahead)), lens=LENS)


# ---------------------------------------------------------------- Pao

STEP = acting.STEP * moves.METRE           # one step of his waddle, in metres


def _ramp(x, y):
    """How high the door's landing and ramp are under a place on them (props/door.forma): level
    to the landing's edge, 1.4 m out from the wall, then down 1 m over 5.5 m."""
    return 1.0 - max(0.0, y - (world.DOOR[1] + 1.4)) / 5.5


STOP = (-0.3, -38.62)                       # where he stops: the top of the ramp, at the landing's edge, left of the tree as we see it
OUT_FROM = (STOP[0], STOP[1] - 4 * STEP)    # out of the door: four steps, so that he stops with both feet down
OUT_STARTS = -0.75                          # when he set off, before the shot begins: he is under way at its first frame
OFF = [STOP, (-1.15, -38.75), (-1.2, -37.4)]  # and off: left along the top of the ramp, to go down it by its rail, towards the grove
OFF_STARTS = 2.25                           # when he sets off
TO_GROVE = (-10.5, -17.5, 1.0)              # where the smell comes from


def _path(points):
    return [(x, y, _ramp(x, y)) for x, y in points]


def _walking(points, t, **how):
    pose = moves.walk(_path(points), t, **how)
    pose.pop("far")
    pose.pop("walking")
    return pose


def act(t):
    """Waddling out of the door; stopped, his head tipped right back to take in the dome, his
    ears swinging; his nose up, sniffing; a look to the left, and off at a hurry."""
    looks, smells = CUES["looks"], CUES["smells"]
    calm = moves.alive(t, seed=3)
    # Out of the door and stopped at the top of the ramp; then off again, faster, and livelier.
    if t < OFF_STARTS:
        walk = _walking([OUT_FROM, STOP], t, starts=OUT_STARTS, speed=0.8, eases=0.45, lively=1.1)
    else:
        walk = _walking(OFF, t, starts=OFF_STARTS, speed=1.15, eases=0.3, lively=1.35)
    # Standing: what the waddle left his feet doing, with the rest of him at rest.
    still = dict(walk, rock=calm["rock"], head_tilt=calm["head_tilt"], twist=0.0, bow=0.0, crouch=0.0, plump=0.0,
                 head_nod=0.0, arm_l=mf.arm(4, 6, 0, 8), arm_r=mf.arm(4, 6, 0, 8))
    standing = fx.smooth(t, 0.72, 0.35) * (1.0 - fx.smooth(t, OFF_STARTS - 0.05, 0.25))
    pose = acting.blend(walk, still, standing)
    pose["breath"] = calm["breath"]
    pose["eyes"] = calm["eyes"]

    # The look up: a dip, then his head goes right back, past where it stops, and settles. His
    # ears swing back with it (their springs add the swing), and he leans back a little.
    dip = mf.bump(t, looks - 0.12, 0.2)
    back = fx.smooth(t, looks, 0.32) + 0.12 * mf.settle(t, looks + 0.3, 1.6, 4.0)
    down = fx.smooth(t, smells - 0.25, 0.3)                  # out of it as the smell reaches him
    up = back * (1.0 - down)
    pose["head_nod"] = pose.get("head_nod", 0.0) + 4.0 * dip - 34.0 * up
    pose["crouch"] = pose.get("crouch", 0.0) + 3.0 * dip
    pose["bow"] = pose.get("bow", 0.0) - 4.0 * up
    # Taking it in: his head goes slowly from his left to his right as he stares.
    pose["head_yaw"] = pose.get("head_yaw", 0.0) + (10.0 - 22.0 * fx.smooth(t, looks + 0.35, 0.9)) * up
    pose = moves.face(pose, "awe", up)

    # The smell: his nose lifts, and sniffs, three times.
    sniffs = fx.smooth(t, smells, 0.12) * (1.0 - fx.smooth(t, smells + 0.4, 0.15))
    pose["head_nod"] += -9.0 * sniffs - 3.0 * sniffs * math.sin(2 * math.pi * 7.0 * (t - smells)) ** 2
    pricked = fx.smooth(t, smells, 0.2)
    pose = moves.face(pose, "hungry", pricked * 0.8)
    pose["mouth"] = max(pose.get("mouth", 0.0), 0.06 * sniffs)
    # A look to the left, where it comes from: eyes first, then his head, then all of him. As
    # his body comes round, his head comes back to the middle.
    body = fx.smooth(t, OFF_STARTS - 0.12, 0.3)
    aim = moves.look_at(dict(pose, at=_path([STOP])[0], heading=180.0), TO_GROVE)
    turn = fx.smooth(t, smells + 0.2, 0.2) * (1.0 - body)
    pose["head_yaw"] += (aim["head_yaw"] - pose["head_yaw"]) * turn
    pose["look"] = fx.mix(pose.get("look", (0.0, 0.0)), aim["look"], fx.smooth(t, smells + 0.12, 0.12) * (1.0 - body))
    # A crouch, as he gathers himself to go; and he turns to the way he is going.
    pose["crouch"] += 5.0 * mf.bump(t, OFF_STARTS - 0.2, 0.35)
    pose["heading"] = moves.turned(180.0, walk["heading"] if t >= OFF_STARTS else acting.heading_to(*_path(OFF)[:2]), body)
    # His ears: back a little as his head goes back, and swinging (their springs do that); then
    # up and forward at the smell.
    ears = 4.0 * up - 8.0 * pricked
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
FROST = 10.0                                # how far its frost reaches from there, as a rule: over the panes round it, so that it reads 66 m off
HOLE = 1.1                                  # how far the hole reaches: no glass in it, and the sky shows
RAYS = 12                                   # how many cracks run out from it
WIDE = 0.75                                 # how wide a crack is where it starts: wide enough to show from the floor
# How far from the dome's middle the frost lies. The ribs are 47.8 to 48.2 m out, and the
# crown's cap 47.7: the frost is in front of them all, as if it had grown over the steel too.
# Behind the ribs, the crowd of them that meets at the crown crossed the star, and no one could
# have told the cracks from the steel.
ON = 47.6
FROST_GLOWS = 1.1                           # how brightly the frost shows: it catches the Earth's light
PUFF = 0.012                                # one more puff of mist out of the hole so often
PLUME_GLOWS = 3.2                           # how brightly the plume shows: the brightest thing in the picture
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
    outer = FROST * (0.7 * _wobble(a, seed + 1, 0.3) + 0.35 * fingers)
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
    # A tight jet, so that it trails as a plume rather than spreading as a cloud.
    throw = out[None, :] * rng.uniform(8.0, 10.0, (table, 1)) - frame["up"][None, :] * rng.uniform(15.0, 19.0, (table, 1)) \
        - frame["across"][None, :] * rng.uniform(1.5, 3.0, (table, 1)) + rng.normal(0.0, 0.6, (table, 3))
    return dict(start=start, throw=throw, takes=rng.uniform(2.2, 3.2, table), size=rng.uniform(0.5, 0.8, table), grow=rng.uniform(3.0, 5.0, table),
                thick=rng.uniform(0.35, 0.6, table))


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
    thick = j["thick"][which] * np.clip(age / 0.3, 0.0, 1.0) ** 2 * (1.0 - u) ** 1.3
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
    dark = stage.paint("dome_crack_lines", "#14171c", rough=0.9)
    cracks = stage.shape("DomeCracks", _on_glass(frame, np.array(corners), far=ON - 0.03), np.array(faces), material=dark)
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

MOTES = 320
MOTE_BOX = ((-1.5, -41.2, 1.05), (1.6, -36.5, 4.0))       # the air of the doorway and over the landing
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

RIM = 260.0                                 # watts of the Earth's cold light, from ahead of him, to edge him against the valley


def dress(stage):
    _crack(stage)
    stage.kept["glints"] = _glints(stage, "dome_dust", "#b9b6ae")
    stage.motes("DomeDust", np.zeros((1, 3)), 0.001, material=stage.kept["glints"])
    # The sill is in deep shadow, and from behind he is a shape against the valley: a cold light
    # from out in the dome, high and to the right, edges his ears and shoulders.
    stage.kept["rim"] = stage.spot(at=(1.6, -35.4, 3.6), look=(0.05, -38.7, 1.8), strength=RIM, colour=world.EARTHLIGHT, cone=26.0, edge=0.6, size=0.4,
                                   name="DomeRim")


def tick(stage, t):
    dome.door(stage, _door(t))
    dome.lantern(stage, 0.0)                # out: no gold before the lantern blinks on in S04
    _plume(stage, t)
    _dust(stage, t)
