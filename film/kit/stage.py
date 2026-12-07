"""The stage: Blender, set for a shot.

A set is built on it once: `bring` what Forma made, give it materials and lights. Then, for
each frame, Panda's mesh is swapped for that frame's, the camera is put in its place, and the
frame is rendered with Cycles.

    stage = Stage("draft")
    room = stage.bring(sets.made("pao/sets/cryo.forma"))
    stage.panel(at=(0, -2, 3), look=(0, 0, 1), strength=400, colour="#9fc4ff", size=2)
    for frame in takes:                                  # from acting.bake
        stage.panda(frame)
        stage.shoot_from(at=(0, -4, 1.2), look=(0, 0, 0.7), lens=35)
        stage.render(".build/try/%04d.png" % n)

How things are written here:

    lengths     metres
    places      (x, y, z): x to our right, y away from us, z up
    angles      degrees
    colours     as on a screen: "#ffcc66", or (red, green, blue) from 0 to 1
    lights      Blender's own strengths: watts for a lamp, a spot or a panel, and watts a
                square metre for the sun (3 is a clear day on Earth)

This is the only part of the kit that needs Blender (the `bpy` module, 5.x). Nothing is keyed
in Blender: whatever moves is moved by the shot, every frame, in its `tick`.
"""
import math
from pathlib import Path

import bpy
import numpy as np
from mathutils import Matrix, Vector

from . import acting
from .shoot import LOOKS

SETTINGS = {
    "render.engine": "CYCLES",
    "cycles.device": "CPU",
    "render.resolution_percentage": 100,
    "render.fps": acting.FPS,
    "cycles.use_adaptive_sampling": False,
    "cycles.use_denoising": True,
    "cycles.denoiser": "OPENIMAGEDENOISE",
    "cycles.denoising_input_passes": "RGB_ALBEDO_NORMAL",
    "cycles.denoising_prefilter": "FAST",
    "cycles.denoising_quality": "HIGH",
    "cycles.use_light_tree": True,
    "cycles.volume_bounces": 0,
    "cycles.transparent_max_bounces": 8,
    "cycles.caustics_reflective": False,
    "cycles.caustics_refractive": False,
    "cycles.blur_glossy": 1.0,
    "cycles.sample_clamp_direct": 0.0,
    "cycles.sample_clamp_indirect": 10.0,
    "cycles.seed": 0,
    "cycles.use_animated_seed": False,
    "render.use_persistent_data": True,
    "render.use_motion_blur": False,
    "render.film_transparent": False,
    "render.image_settings.file_format": "PNG",
    "render.image_settings.color_mode": "RGB",
    "render.image_settings.color_depth": "8",
    "render.image_settings.compression": 15,
    "view_settings.view_transform": "AgX",
    "view_settings.look": "AgX - Medium High Contrast",
}


def linear(v):
    """A screen's number (0 to 1) as the amount of light it stands for. Works on arrays."""
    v = np.asarray(v, np.float64)
    return np.where(v <= 0.04045, v / 12.92, ((v + 0.055) / 1.055) ** 2.4)


def colour(c):
    """A colour as Blender wants it: red, green and blue as amounts of light, and 1."""
    if isinstance(c, str):
        text = c.lstrip("#")
        c = tuple(int(text[i:i + 2], 16) / 255 for i in (0, 2, 4))
    return tuple(float(x) for x in linear(c[:3])) + (1.0,)


def fur_colours(painted):
    """Panda's painted colours as the stage's lights want them. The app paints its black
    patches a dark grey, which is right for a flat drawing; under a film's lights that grey
    would look grey. So what is dark is pulled down to black fur, and what is light is kept."""
    lit = linear(painted)
    bright = lit.max(axis=1, keepdims=True)
    return lit * np.clip(bright / 0.25, 0.28, 1.0)


def _set(scene, settings):
    for path, value in settings.items():
        thing, parts = scene, path.split(".")
        for part in parts[:-1]:
            thing = getattr(thing, part)
        setattr(thing, parts[-1], value)


def _aim(thing, at, look, roll=0.0):
    """Puts a camera or a light at a place, looking at another."""
    way = Vector(look) - Vector(at)
    turn = way.to_track_quat("-Z", "Y").to_matrix().to_4x4()
    if roll:
        turn = turn @ Matrix.Rotation(math.radians(roll), 4, "Z")
    thing.matrix_world = Matrix.Translation(Vector(at)) @ turn


class Stage:
    """Blender, emptied, and set to render the way `look` says ("final", "draft", "rough",
    or the settings themselves as a dictionary like one of LOOKS)."""

    def __init__(self, look="draft", size=None):
        bpy.ops.wm.read_factory_settings(use_empty=True)
        self.scene = bpy.context.scene
        self.look = dict(LOOKS[look]) if isinstance(look, str) else dict(look)
        if size:
            self.look["size"] = tuple(size)
        _set(self.scene, SETTINGS)
        self.scene.render.resolution_x, self.scene.render.resolution_y = self.look["size"]
        self.scene.cycles.samples = self.look["samples"]
        n = self.look["bounces"]
        _set(self.scene, {"cycles.max_bounces": n, "cycles.diffuse_bounces": min(n, 2), "cycles.glossy_bounces": min(n, 2),
                          "cycles.transmission_bounces": max(n, 2)})
        for path, value in self.look.get("settings", {}).items():
            _set(self.scene, {path: value})
        self.world = bpy.data.worlds.new("Sky")
        self.scene.world = self.world
        self.world.cycles.sampling_method = "NONE"            # a dark sky lights nothing: no need to aim rays at it
        self.sky("#000000")
        eye = bpy.data.cameras.new("Camera")
        eye.clip_start, eye.clip_end = 0.05, 5000.0
        self.eye = self._add(bpy.data.objects.new("Camera", eye))
        self.scene.camera = self.eye
        self.pao = None                  # Panda's object, once `panda` has been called
        self.take = None                 # the mesh it has now, with its sockets
        self.t = 0.0                     # the time in the shot, in seconds: set by whoever renders it
        self.kept = {}                   # whatever a shot wants to find again in its tick
        self._after = None               # what is done to a frame once it is rendered (see `air` and `bloom`)

    # ------------------------------------------------------------ things

    def _add(self, thing, under=None):
        self.scene.collection.objects.link(thing)
        if under is not None:
            thing.parent = under
        return thing

    def thing(self, name):
        """Something on the stage, by its name."""
        return bpy.data.objects[name]

    def bring(self, path, name=None, at=(0.0, 0.0, 0.0), turn=0.0, size=1.0, glass="thin"):
        """Brings in a .glb file (a set or a prop that Forma made) and gives what it holds: a
        dictionary of its objects by name, with the whole of it under the name "" (an empty
        object that the rest hang from: move that, and everything moves).

        A material that lets light through is made into `glass` of the cheap kind (see
        `glass`); pass None to leave it as it came."""
        before = set(bpy.data.objects)
        bpy.ops.import_scene.gltf(filepath=str(path))
        new = [o for o in bpy.data.objects if o not in before]
        root = self._add(bpy.data.objects.new(name or Path(path).stem, None))
        for o in new:
            if o.parent is None:
                o.parent = root
        self.place(root, at, turn, size)
        if glass:
            for o in new:
                for slot in getattr(o, "material_slots", ()):
                    m = slot.material
                    bsdf = m and m.node_tree and m.node_tree.nodes.get("Principled BSDF")
                    if bsdf and bsdf.inputs["Transmission Weight"].default_value > 0.0:
                        tint = tuple(bsdf.inputs["Base Color"].default_value)[:3]
                        self._glass(m, tint, glass, bsdf.inputs["IOR"].default_value)
        out = {o.name: o for o in new}
        out[""] = root
        return out

    def place(self, thing, at=None, turn=None, size=None):
        """Moves something: to a place, turned about the upright (degrees, anticlockwise seen
        from above; or three angles, about x, y and z), and scaled."""
        if at is not None:
            thing.location = at
        if turn is not None:
            thing.rotation_euler = (0.0, 0.0, math.radians(turn)) if isinstance(turn, (int, float)) else tuple(math.radians(a) for a in turn)
        if size is not None:
            thing.scale = (size,) * 3 if isinstance(size, (int, float)) else tuple(size)
        return thing

    def copy(self, thing, at=None, turn=None, size=None, name=None):
        """One more of something. It shares the first one's mesh, so a thousand cost little."""
        twin = thing.copy()
        if name:
            twin.name = name
        self._add(twin, thing.parent)
        return self.place(twin, at, turn, size)

    def hide(self, thing, hidden=True):
        """Takes something out of the picture (and its children with it), or puts it back."""
        thing.hide_render = hidden
        for child in thing.children_recursive:
            child.hide_render = hidden

    def shape(self, name, corners, triangles, colours=None, normals=None, material=None, flat=False, more=None):
        """A mesh from numbers, as an object on the stage. Called again with the same name it
        swaps the mesh and keeps the object, so a shape may change every frame.

            corners    (n, 3) places
            triangles  (m, 3) which corners each joins, anticlockwise seen from outside
            colours    (n, 3) one for each corner, as amounts of light (see `linear`); a
                       material reads them as the colour attribute "Col"
            normals    (n, 3) which way the surface faces at each corner, if the mesh's own
                       will not do
            more       other numbers for each corner, by name: {"shine": (n,)}"""
        thing = bpy.data.objects.get(name)
        if thing is None:
            thing = self._add(bpy.data.objects.new(name, bpy.data.meshes.new(name)))
            if material is not None:
                thing.data.materials.append(material)
        me = thing.data
        me.clear_geometry()
        corners = np.ascontiguousarray(corners, np.float32)
        triangles = np.ascontiguousarray(triangles, np.int32)
        me.vertices.add(len(corners))
        me.loops.add(len(triangles) * 3)
        me.polygons.add(len(triangles))
        me.attributes["position"].data.foreach_set("vector", corners.reshape(-1))
        me.attributes[".corner_vert"].data.foreach_set("value", triangles.reshape(-1))
        me.polygons.foreach_set("loop_start", np.arange(0, len(triangles) * 3, 3, dtype=np.int32))
        if colours is not None:
            rgba = np.ones((len(corners), 4), np.float32)
            rgba[:, :3] = colours
            me.color_attributes.new("Col", "FLOAT_COLOR", "POINT").data.foreach_set("color", rgba.reshape(-1))
        if normals is not None:
            me.attributes.new("custom_normal", "FLOAT_VECTOR", "POINT").data.foreach_set("vector", np.ascontiguousarray(normals, np.float32).reshape(-1))
        for key, values in (more or {}).items():
            me.attributes.new(key, "FLOAT", "POINT").data.foreach_set("value", np.ascontiguousarray(values, np.float32))
        if flat:
            me.attributes.new("sharp_face", "BOOLEAN", "FACE").data.foreach_set("value", np.ones(len(triangles), bool))
        me.update()
        return thing

    def motes(self, name, at, size, material=None, turn=None):
        """Many small things at once (dust, sparks, splinters of glass, snow), as one mesh:
        a small four-sided chip at each place of `at` (n, 3), `size` across (one number, or
        one for each). `turn` (n,) spins each about its own middle, in degrees. Called again
        with the same name it moves them, so they can fly: see fx.py."""
        at = np.asarray(at, np.float32).reshape(-1, 3)
        n = len(at)
        size = np.broadcast_to(np.asarray(size, np.float32), (n,))
        chip = np.array([[1, 1, 1], [1, -1, -1], [-1, 1, -1], [-1, -1, 1]], np.float32) * 0.5
        if turn is not None:
            a = np.radians(np.broadcast_to(np.asarray(turn, np.float32), (n,)))
            c, s = np.cos(a), np.sin(a)
            x, y, z = chip[:, 0], chip[:, 1], chip[:, 2]
            spun = np.stack([c[:, None] * x - s[:, None] * y, s[:, None] * x + c[:, None] * y, np.broadcast_to(z, (n, 4))], axis=2)
            spun = np.stack([spun[:, :, 0], c[:, None] * spun[:, :, 1] - s[:, None] * spun[:, :, 2],
                             s[:, None] * spun[:, :, 1] + c[:, None] * spun[:, :, 2]], axis=2)
        else:
            spun = np.broadcast_to(chip, (n, 4, 3))
        corners = (at[:, None, :] + spun * size[:, None, None]).reshape(-1, 3)
        faces = np.array([[0, 1, 2], [0, 3, 1], [0, 2, 3], [1, 3, 2]], np.int32)
        triangles = (np.arange(n, dtype=np.int32)[:, None, None] * 4 + faces[None]).reshape(-1, 3)
        return self.shape(name, corners, triangles, material=material, flat=True)

    def picture(self, name, image, at, wide, turn=(90.0, 0.0, 0.0), glows=0.0, rough=0.9):
        """A flat picture from a .png or .jpg file: a drawing pinned to a wall, a label, a
        screen. It is `wide` metres across and as tall as the picture's shape makes it, its
        middle at `at`. As it comes it stands upright and faces -y, towards a camera in
        front of the set; `turn` (three angles) says otherwise, and (0, 0, 0) lays it flat
        on the floor, face up. What is clear in the file is clear on the stage. With
        `glows`, it gives off its own light, as a screen does."""
        picture = bpy.data.images.load(str(image), check_existing=True)
        high = wide * picture.size[1] / max(1, picture.size[0])
        thing = self.shape(name, [[-wide / 2, -high / 2, 0], [wide / 2, -high / 2, 0], [wide / 2, high / 2, 0], [-wide / 2, high / 2, 0]],
                           [[0, 1, 2], [0, 2, 3]])
        me = thing.data
        (me.uv_layers.get("UVMap") or me.uv_layers.new(name="UVMap")).data.foreach_set(
            "uv", np.array([0, 0, 1, 0, 1, 1, 0, 0, 1, 1, 0, 1], np.float32))
        m = bpy.data.materials.get(name) or bpy.data.materials.new(name)
        tree = m.node_tree
        bsdf = tree.nodes["Principled BSDF"]
        paper = tree.nodes.get("Picture") or tree.nodes.new("ShaderNodeTexImage")
        paper.name, paper.image = "Picture", picture
        tree.links.new(paper.outputs["Color"], bsdf.inputs["Base Color"])
        tree.links.new(paper.outputs["Alpha"], bsdf.inputs["Alpha"])
        bsdf.inputs["Roughness"].default_value = rough
        if glows:
            tree.links.new(paper.outputs["Color"], bsdf.inputs["Emission Color"])
            bsdf.inputs["Emission Strength"].default_value = glows
        me.materials.clear()
        me.materials.append(m)
        return self.place(thing, at, turn)

    def words(self, name, text, at=None, size=0.1, material=None, turn=(90.0, 0.0, 0.0), deep=0.0, font=None):
        """Words standing in the set: a readout, a number on a door. `size` is how tall a
        capital is, about; `deep` gives the letters thickness. They stand upright facing
        -y unless turned, their middle at `at`. Called again with the same name it changes
        what they say, so a counter can count. `font` is "mono" (every letter as wide as
        the next, for readouts), or the path of a font file; without it, Blender's own."""
        thing = bpy.data.objects.get(name)
        if thing is None:
            letters = bpy.data.curves.new(name, "FONT")
            letters.align_x, letters.align_y = "CENTER", "CENTER"
            if font:
                where = Path(bpy.utils.system_resource("DATAFILES")) / "fonts" / "DejaVuSansMono.woff2" if font == "mono" else Path(font)
                letters.font = bpy.data.fonts.load(str(where), check_existing=True)
            thing = self._add(bpy.data.objects.new(name, letters))
            if material is not None:
                letters.materials.append(material)
        thing.data.body = text
        thing.data.size, thing.data.extrude = size, deep
        return self.place(thing, at, turn if at is not None else None)

    def shaft(self, name, at, look, wide=1.0, hue="#ffd9a0", strength=1.0, narrow=0.05):
        """A beam of light that can be seen in the air, from a place to another: `narrow`
        across where it starts and `wide` where it ends. It is a picture of a beam, not
        one: it lights nothing (put a spot beside it), and costs nearly nothing."""
        start, end = Vector(at), Vector(look)
        long_ = (end - start).length
        n = 40
        a = np.linspace(0, 2 * math.pi, n, endpoint=False)
        ring = np.stack([np.cos(a), np.sin(a)], axis=1)
        corners = np.concatenate([np.c_[ring * narrow / 2, np.zeros(n)], np.c_[ring * wide / 2, np.full(n, -long_)]])
        k = np.arange(n)
        k2 = (k + 1) % n
        triangles = np.concatenate([np.stack([k, k + n, k2], 1), np.stack([k2, k + n, k2 + n], 1)])
        m = bpy.data.materials.get(name)
        if m is None:
            m = bpy.data.materials.new(name)
            tree = m.node_tree
            tree.nodes.clear()
            out = tree.nodes.new("ShaderNodeOutputMaterial")
            clear = tree.nodes.new("ShaderNodeBsdfTransparent")
            light = tree.nodes.new("ShaderNodeEmission")
            light.name = "Glow"
            both = tree.nodes.new("ShaderNodeAddShader")
            edge = tree.nodes.new("ShaderNodeLayerWeight")
            edge.inputs["Blend"].default_value = 0.25
            soft = tree.nodes.new("ShaderNodeMath")                 # brightest where we look through the middle of the beam
            soft.operation = "SUBTRACT"
            soft.inputs[0].default_value = 1.0
            where = tree.nodes.new("ShaderNodeTexCoord")
            parts = tree.nodes.new("ShaderNodeSeparateXYZ")
            along = tree.nodes.new("ShaderNodeMapRange")            # and it thins out towards its far end
            along.inputs["From Min"].default_value, along.inputs["From Max"].default_value = -1.0, 0.0
            along.inputs["To Min"].default_value, along.inputs["To Max"].default_value = 0.0, 1.0
            power = tree.nodes.new("ShaderNodeMath")
            power.operation = "POWER"
            power.inputs[1].default_value = 2.0
            times = tree.nodes.new("ShaderNodeMath")
            times.operation = "MULTIPLY"
            scale = tree.nodes.new("ShaderNodeMath")
            scale.operation = "MULTIPLY"
            scale.name = "Strength"
            link = tree.links.new
            link(edge.outputs["Facing"], soft.inputs[1])
            link(soft.outputs["Value"], power.inputs[0])
            link(where.outputs["Object"], parts.inputs["Vector"])
            link(parts.outputs["Z"], along.inputs["Value"])
            link(power.outputs["Value"], times.inputs[0])
            link(along.outputs["Result"], times.inputs[1])
            link(times.outputs["Value"], scale.inputs[0])
            link(scale.outputs["Value"], light.inputs["Strength"])
            link(clear.outputs["BSDF"], both.inputs[0])
            link(light.outputs["Emission"], both.inputs[1])
            link(both.outputs["Shader"], out.inputs["Surface"])
        tree = m.node_tree
        tree.nodes["Glow"].inputs["Color"].default_value = colour(hue)
        tree.nodes["Strength"].inputs[1].default_value = strength
        tree.nodes["Map Range"].inputs["From Min"].default_value = -long_
        thing = self.shape(name, corners, triangles, material=m)
        for way in ("visible_diffuse", "visible_glossy", "visible_transmission", "visible_shadow", "visible_volume_scatter"):
            setattr(thing, way, False)
        _aim(thing, at, look)
        return thing

    # ------------------------------------------------------------ Panda

    def fur(self):
        """Panda's material: its painted colours, soft as fur, with wet eyes and a wet nose."""
        m = bpy.data.materials.get("Fur")
        if m:
            return m
        m = bpy.data.materials.new("Fur")
        tree = m.node_tree
        bsdf = tree.nodes["Principled BSDF"]
        paint = tree.nodes.new("ShaderNodeVertexColor")
        paint.layer_name = "Col"
        tree.links.new(paint.outputs["Color"], bsdf.inputs["Base Color"])
        shine = tree.nodes.new("ShaderNodeAttribute")
        shine.attribute_name = "shine"
        rough = tree.nodes.new("ShaderNodeMapRange")
        rough.inputs["To Min"].default_value, rough.inputs["To Max"].default_value = 0.85, 0.12
        tree.links.new(shine.outputs["Fac"], rough.inputs["Value"])
        tree.links.new(rough.outputs["Result"], bsdf.inputs["Roughness"])
        bsdf.inputs["Sheen Weight"].default_value = 0.2
        bsdf.inputs["Sheen Roughness"].default_value = 0.5
        return m

    def panda(self, frame, name="Panda"):
        """Puts Panda on the stage as one frame of a take has it (see acting.bake): its mesh,
        where it is and which way it faces. Gives its object."""
        folder = Path(frame.get("folder", "."))
        take = acting.load(folder / frame["mesh"])
        self.pao = self.shape(name, take["corners"], take["triangles"], colours=fur_colours(take["middle"]), normals=take["normals"],
                              material=self.fur(), more={"shine": take["shine"]})
        self.pao.matrix_world = Matrix(acting.placed(frame).tolist())
        self.take = take
        return self.pao

    def socket(self, name):
        """A place on Panda where something can be held or worn, in the set, as it is in the
        frame last given to `panda`: a 4 x 4 matrix. "head", "body", "chest", "ground",
        "arm_l", "arm_r", "foot_l", "foot_r" turn with that part of it; "palm_l", "palm_r"
        and "lips" are places only, and are given facing as Panda's body does."""
        local = np.asarray(self.take[name], np.float64)
        if local.shape != (4, 4):
            point, local = local, np.eye(4)
            local[:3, 3] = point
        return self.pao.matrix_world @ Matrix(local.tolist())

    def hold(self, thing, socket, at=(0.0, 0.0, 0.0), turn=(0.0, 0.0, 0.0), size=1.0):
        """Puts something at one of Panda's sockets, moved and turned from it by `at` and
        `turn` (three angles, about the socket's x, y and z). Call it every frame after
        `panda`, in a shot's tick: then Panda holds it, or wears it."""
        from mathutils import Euler
        offset = Matrix.Translation(Vector(at)) @ Euler(tuple(math.radians(a) for a in turn)).to_matrix().to_4x4() @ Matrix.Scale(size, 4)
        thing.matrix_world = self.socket(socket) @ offset
        return thing

    # ------------------------------------------------------------ materials

    def paint(self, name, hue="#808080", rough=0.7, metal=0.0, glow=None, glows=1.0, sheen=0.0, coat=0.0, see=1.0):
        """A plain material, made once and found again by its name: a colour, how rough
        (0 mirror, 1 chalk), how much of a metal, and, if it gives off light, the colour of
        its `glow` and how strongly it `glows`. `see` under 1 lets the eye through it a
        little, as a thin veil does."""
        m = bpy.data.materials.get(name) or bpy.data.materials.new(name)
        bsdf = m.node_tree.nodes["Principled BSDF"]
        bsdf.inputs["Base Color"].default_value = colour(hue)
        bsdf.inputs["Roughness"].default_value = rough
        bsdf.inputs["Metallic"].default_value = metal
        bsdf.inputs["Sheen Weight"].default_value = sheen
        bsdf.inputs["Coat Weight"].default_value = coat
        bsdf.inputs["Alpha"].default_value = see
        if glow is not None:
            bsdf.inputs["Emission Color"].default_value = colour(glow)
            bsdf.inputs["Emission Strength"].default_value = glows
        return m

    def glow(self, name, hue="#ffffff", glows=10.0, lights=True):
        """A material that is only light: a lamp's bulb, a screen, a beacon. With `lights`
        False it shows in the picture and in reflections, but lights nothing itself (put a
        lamp next to it): the picture is then much less grainy."""
        m = bpy.data.materials.get(name) or bpy.data.materials.new(name)
        tree = m.node_tree
        tree.nodes.clear()
        out = tree.nodes.new("ShaderNodeOutputMaterial")
        shine = tree.nodes.new("ShaderNodeEmission")
        shine.name = "Glow"
        shine.inputs["Color"].default_value = colour(hue)
        shine.inputs["Strength"].default_value = glows
        if lights:
            tree.links.new(shine.outputs["Emission"], out.inputs["Surface"])
        else:
            path = tree.nodes.new("ShaderNodeLightPath")
            black = tree.nodes.new("ShaderNodeBsdfTransparent")
            black.inputs["Color"].default_value = (0, 0, 0, 1)
            mix = tree.nodes.new("ShaderNodeMixShader")
            tree.links.new(path.outputs["Is Diffuse Ray"], mix.inputs["Factor"])
            tree.links.new(shine.outputs["Emission"], mix.inputs[1])
            tree.links.new(black.outputs["BSDF"], mix.inputs[2])
            tree.links.new(mix.outputs["Shader"], out.inputs["Surface"])
        return m

    def glows(self, material, strength=None, hue=None):
        """Changes how strongly a material glows, and in what colour: one made by `glow` or
        `paint`, or one a set came with. Call it in a tick to make a light flicker or pulse."""
        m = bpy.data.materials[material] if isinstance(material, str) else material
        node = m.node_tree.nodes.get("Glow")
        if node:
            where, how = node.inputs["Color"], node.inputs["Strength"]
        else:
            bsdf = m.node_tree.nodes["Principled BSDF"]
            where, how = bsdf.inputs["Emission Color"], bsdf.inputs["Emission Strength"]
        if hue is not None:
            where.default_value = colour(hue)
        if strength is not None:
            how.default_value = strength
        return m

    def glass(self, name, tint="#eaf6ff", kind="thin", bend=1.45):
        """Glass, of a kind that Cycles can afford:

            "thin"   a pane: shows what is behind it unbent, and mirrors a little, more at a
                     slant. Light goes through it as if it were not there. The cheapest.
            "thick"  a lens, a visor, a jar: bends what is seen through it, mirrors, and
                     still lets light through it to what is inside."""
        m = bpy.data.materials.get(name) or bpy.data.materials.new(name)
        return self._glass(m, colour(tint)[:3], kind, bend)

    def _glass(self, m, tint, kind, bend):
        tree = m.node_tree
        tree.nodes.clear()
        out = tree.nodes.new("ShaderNodeOutputMaterial")
        path = tree.nodes.new("ShaderNodeLightPath")
        clear = tree.nodes.new("ShaderNodeBsdfTransparent")
        clear.inputs["Color"].default_value = (*tint, 1.0)
        mix = tree.nodes.new("ShaderNodeMixShader")
        if kind == "thick":
            body = tree.nodes.new("ShaderNodeBsdfGlass")
            body.inputs["Color"].default_value = (*tint, 1.0)
            body.inputs["Roughness"].default_value = 0.0
            body.inputs["IOR"].default_value = bend
            both = tree.nodes.new("ShaderNodeMath")
            both.operation = "MAXIMUM"
            tree.links.new(path.outputs["Is Shadow Ray"], both.inputs[0])
            tree.links.new(path.outputs["Is Diffuse Ray"], both.inputs[1])
            tree.links.new(both.outputs["Value"], mix.inputs["Factor"])
            tree.links.new(body.outputs["BSDF"], mix.inputs[1])
            tree.links.new(clear.outputs["BSDF"], mix.inputs[2])
        else:
            mirror = tree.nodes.new("ShaderNodeBsdfGlossy")
            mirror.inputs["Roughness"].default_value = 0.0
            slant = tree.nodes.new("ShaderNodeFresnel")
            slant.inputs["IOR"].default_value = bend
            lit = tree.nodes.new("ShaderNodeMath")
            lit.operation = "SUBTRACT"
            lit.inputs[0].default_value = 1.0
            times = tree.nodes.new("ShaderNodeMath")
            times.operation = "MULTIPLY"
            tree.links.new(path.outputs["Is Shadow Ray"], lit.inputs[1])
            tree.links.new(slant.outputs["Factor"], times.inputs[0])
            tree.links.new(lit.outputs["Value"], times.inputs[1])
            tree.links.new(times.outputs["Value"], mix.inputs["Factor"])
            tree.links.new(clear.outputs["BSDF"], mix.inputs[1])
            tree.links.new(mirror.outputs["BSDF"], mix.inputs[2])
        tree.links.new(mix.outputs["Shader"], out.inputs["Surface"])
        return m

    def mottle(self, material, hue, scale=2.0, detail=4.0, bump=0.0, stretch=(1.0, 1.0, 1.0), sharp=0.5, rough=None):
        """Breaks up a material's one flat colour with patches of a second, as weather,
        dust, bark or rust would: one made by `paint`, or one a set came with (by name).
        `scale` is how many patches to a metre, `stretch` pulls them out along x, y or z
        ((1, 1, 6) for the streaks of bark), `sharp` (0 to 1) is how hard their edges are,
        and `bump` makes them stand out of the surface. `rough`, if given, is how rough the
        second colour is: (the first keeps its own)."""
        m = bpy.data.materials[material] if isinstance(material, str) else material
        tree = m.node_tree
        bsdf = tree.nodes["Principled BSDF"]
        first = tuple(bsdf.inputs["Base Color"].default_value)
        where = tree.nodes.new("ShaderNodeTexCoord")
        size = tree.nodes.new("ShaderNodeMapping")
        size.inputs["Scale"].default_value = tuple(1.0 / v for v in stretch)
        noise = tree.nodes.new("ShaderNodeTexNoise")
        noise.inputs["Scale"].default_value = scale
        noise.inputs["Detail"].default_value = detail
        edge = tree.nodes.new("ShaderNodeMapRange")
        edge.inputs["From Min"].default_value, edge.inputs["From Max"].default_value = 0.5 - 0.5 * (1 - sharp) - 0.02, 0.5 + 0.5 * (1 - sharp) + 0.02
        mix = tree.nodes.new("ShaderNodeMix")
        mix.data_type = "RGBA"
        mix.inputs["A"].default_value = first
        mix.inputs["B"].default_value = colour(hue)
        link = tree.links.new
        link(where.outputs["Object"], size.inputs["Vector"])
        link(size.outputs["Vector"], noise.inputs["Vector"])
        link(noise.outputs["Factor"], edge.inputs["Value"])
        link(edge.outputs["Result"], mix.inputs["Factor"])
        link(mix.outputs["Result"], bsdf.inputs["Base Color"])
        if rough is not None:
            both = tree.nodes.new("ShaderNodeMapRange")
            both.inputs["To Min"].default_value, both.inputs["To Max"].default_value = bsdf.inputs["Roughness"].default_value, rough
            link(edge.outputs["Result"], both.inputs["Value"])
            link(both.outputs["Result"], bsdf.inputs["Roughness"])
        if bump:
            raised = tree.nodes.new("ShaderNodeBump")
            raised.inputs["Strength"].default_value = bump
            link(noise.outputs["Factor"], raised.inputs["Height"])
            link(raised.outputs["Normal"], bsdf.inputs["Normal"])
        return m

    def dress(self, thing, material):
        """Gives something a material (and, with a name of the set's own, everything under it)."""
        for one in [thing] + list(thing.children_recursive):
            if getattr(one, "type", "") == "MESH":
                one.data.materials.clear()
                one.data.materials.append(material)
        return thing

    # ------------------------------------------------------------ light

    def _light(self, kind, name, strength, hue):
        lamp = bpy.data.lights.new(name, kind)
        lamp.energy = strength
        lamp.color = colour(hue)[:3]
        return self._add(bpy.data.objects.new(name, lamp))

    def sun(self, at=(1.0, -1.0, 2.0), strength=3.0, colour="#ffffff", soft=1.0, name="Sun"):
        """Light from far away, all one way: from the side of the set that `at` is on. `soft`
        is how wide the sun is in the sky, in degrees: the wider, the softer the shadows."""
        thing = self._light("SUN", name, strength, colour)
        thing.data.angle = math.radians(soft)
        _aim(thing, at, (0.0, 0.0, 0.0))
        return thing

    def lamp(self, at, strength=100.0, colour="#ffffff", size=0.1, name="Lamp"):
        """A bulb: light all round from one place. `size` is how big the bulb is."""
        thing = self._light("POINT", name, strength, colour)
        thing.data.shadow_soft_size = size
        thing.location = at
        return thing

    def spot(self, at, look, strength=1000.0, colour="#ffffff", cone=40.0, edge=0.3, size=0.1, name="Spot"):
        """A torch: a cone of light, `cone` degrees wide, from one place to another."""
        thing = self._light("SPOT", name, strength, colour)
        thing.data.spot_size, thing.data.spot_blend, thing.data.shadow_soft_size = math.radians(cone), edge, size
        _aim(thing, at, look)
        return thing

    def panel(self, at, look, strength=500.0, colour="#ffffff", size=2.0, name="Panel"):
        """A window of light: soft, from a square `size` across (or (width, height))."""
        thing = self._light("AREA", name, strength, colour)
        if isinstance(size, (int, float)):
            thing.data.size = size
        else:
            thing.data.shape, thing.data.size, thing.data.size_y = "RECTANGLE", size[0], size[1]
        _aim(thing, at, look)
        return thing

    def lit(self, thing, strength=None, colour_=None):
        """Changes a light: how strong, what colour. For a tick."""
        if strength is not None:
            thing.data.energy = strength
        if colour_ is not None:
            thing.data.color = colour(colour_)[:3]
        return thing

    def sky(self, hue="#000000", strength=1.0, stars=0.0, lights=False):
        """What is seen where there is nothing: one colour, and stars if `stars` is how bright
        they are (30 is a sky full of them, with no air in the way). With `lights`, the sky
        also lights the set, as a day's sky does."""
        tree = self.world.node_tree
        tree.nodes.clear()
        out = tree.nodes.new("ShaderNodeOutputWorld")
        back = tree.nodes.new("ShaderNodeBackground")
        back.inputs["Color"].default_value = colour(hue)
        back.inputs["Strength"].default_value = strength
        self.world.cycles.sampling_method = "AUTOMATIC" if lights else "NONE"
        if stars <= 0:
            tree.links.new(back.outputs["Background"], out.inputs["Surface"])
            return
        where = tree.nodes.new("ShaderNodeTexCoord")
        cells = tree.nodes.new("ShaderNodeTexVoronoi")
        cells.feature = "F1"
        cells.inputs["Scale"].default_value = 220.0
        near = tree.nodes.new("ShaderNodeMath")
        near.operation = "LESS_THAN"
        near.inputs[1].default_value = 0.07
        parts = tree.nodes.new("ShaderNodeSeparateColor")
        few = tree.nodes.new("ShaderNodeMath")
        few.operation = "POWER"
        few.inputs[1].default_value = 4.0
        both = tree.nodes.new("ShaderNodeMath")
        both.operation = "MULTIPLY"
        bright = tree.nodes.new("ShaderNodeMath")
        bright.operation = "MULTIPLY"
        bright.inputs[1].default_value = stars
        shine = tree.nodes.new("ShaderNodeBackground")
        shine.inputs["Color"].default_value = (1.0, 0.95, 0.9, 1.0)
        add = tree.nodes.new("ShaderNodeAddShader")
        link = tree.links.new
        link(where.outputs["Generated"], cells.inputs["Vector"])
        link(cells.outputs["Distance"], near.inputs[0])
        link(cells.outputs["Color"], parts.inputs["Color"])
        link(parts.outputs["Red"], few.inputs[0])
        link(near.outputs["Value"], both.inputs[0])
        link(few.outputs["Value"], both.inputs[1])
        link(both.outputs["Value"], bright.inputs[0])
        link(bright.outputs["Value"], shine.inputs["Strength"])
        link(back.outputs["Background"], add.inputs[0])
        link(shine.outputs["Background"], add.inputs[1])
        link(add.outputs["Shader"], out.inputs["Surface"])

    # ------------------------------------------------------------ the camera, and the picture

    def shoot_from(self, at, look, lens=35.0, roll=0.0, focus=None, blur=2.8):
        """Where the camera is, what it looks at, and its lens in millimetres (24 wide, 35
        the eye's, 85 close). `roll` tips it over. With `focus` (a place, or how far), what
        is nearer or further goes soft, the more the smaller `blur` is."""
        _aim(self.eye, at, look, roll)
        eye = self.eye.data
        eye.lens = lens
        eye.dof.use_dof = focus is not None
        if focus is not None:
            eye.dof.focus_distance = float(focus) if isinstance(focus, (int, float)) else (Vector(focus) - Vector(at)).length
            eye.dof.aperture_fstop = blur

    def expose(self, stops=0.0):
        """Makes the whole picture brighter or darker, as a camera's exposure does: +1 is
        twice the light, -1 half. For a set that is lit right but for how bright it is."""
        self.scene.view_settings.exposure = stops

    def air(self, hue="#203050", start=4.0, depth=40.0, thick=0.8):
        """Air that can be seen: what is far goes towards one colour, from `start` metres
        away to wholly so at `start + depth` (times `thick`). Much cheaper than real fog.
        Not for the Moon outside: there is no air there."""
        self._after = dict(self._after or {}, air=dict(hue=hue, thick=thick))
        mist = self.world.mist_settings
        mist.start, mist.depth, mist.falloff = start, depth, "LINEAR"
        self.scene.view_layers[0].use_pass_mist = True
        self._finish()

    def bloom(self, strength=0.5, over=1.0, size=0.5):
        """What is very bright spills light round itself, as in a lens: lamps, the sun on a
        helmet. `over` is how bright a thing must be to do so."""
        self._after = dict(self._after or {}, bloom=dict(strength=strength, over=over, size=size))
        self._finish()

    def _finish(self):
        """Builds what is done to each frame after Cycles: air first, then bloom."""
        scene = self.scene
        for old in list(scene.compositor_effects):
            scene.compositor_effects.remove(old)
        tree = bpy.data.node_groups.new("After", "CompositorNodeTree")
        tree.interface.new_socket("Image", in_out="OUTPUT", socket_type="NodeSocketColor")
        layers = tree.nodes.new("CompositorNodeRLayers")
        layers.scene = scene
        out = tree.nodes.new("NodeGroupOutput")
        picture = layers.outputs["Image"]
        self._nodes = {}
        air = self._after.get("air")
        if air:
            mix = tree.nodes.new("ShaderNodeMix")
            mix.data_type, mix.blend_type = "RGBA", "MIX"
            thick = tree.nodes.new("ShaderNodeMath")
            thick.operation = "MULTIPLY"
            thick.inputs[1].default_value = air["thick"]
            tree.links.new(layers.outputs["Mist"], thick.inputs[0])
            tree.links.new(thick.outputs["Value"], mix.inputs["Factor"])
            tree.links.new(picture, mix.inputs["A"])
            mix.inputs["B"].default_value = colour(air["hue"])
            picture = mix.outputs["Result"]
            self._nodes["air"], self._nodes["thick"] = mix, thick
        bloom = self._after.get("bloom")
        if bloom:
            glare = tree.nodes.new("CompositorNodeGlare")
            glare.inputs["Type"].default_value = "Bloom"
            glare.inputs["Quality"].default_value = "Medium"
            glare.inputs["Threshold"].default_value = bloom["over"]
            glare.inputs["Strength"].default_value = bloom["strength"]
            glare.inputs["Size"].default_value = bloom["size"]
            tree.links.new(picture, glare.inputs["Image"])
            picture = glare.outputs["Image"]
            self._nodes["bloom"] = glare
        tree.links.new(picture, out.inputs["Image"])
        effect = scene.compositor_effects.new("After")
        effect.node_group = tree
        scene.render.use_compositing = True

    def render(self, path):
        """Renders the frame as it stands, to a .png file."""
        self.scene.render.filepath = str(path)
        bpy.ops.render.render(write_still=True)
        return path
