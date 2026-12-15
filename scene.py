"""Blender-only renderer. Geometry is procedural and original; no input assets."""
import json
from math import radians
from pathlib import Path
import sys
import bpy
from mathutils import Vector

def material(name, color, metallic=0):
    m = bpy.data.materials.new(name)
    m.diffuse_color = (*color, 1)
    m.use_nodes = True
    bsdf = m.node_tree.nodes.get("Principled BSDF")
    bsdf.inputs["Base Color"].default_value = (*color, 1)
    bsdf.inputs["Metallic"].default_value = metallic
    bsdf.inputs["Roughness"].default_value = .35
    return m

def block(name, loc, size, mat, parent=None, bevel=.08):
    bpy.ops.mesh.primitive_cube_add(size=1)
    obj = bpy.context.object
    obj.name, obj.dimensions = name, size
    bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
    obj.parent, obj.location = parent, loc
    obj.data.materials.append(mat)
    b = obj.modifiers.new("Rounded edges", "BEVEL")
    b.width, b.segments = bevel, 4
    obj.modifiers.new("Face normals", "WEIGHTED_NORMAL")
    return obj

def joint(name, loc, parent=None):
    obj = bpy.data.objects.new(name, None)
    bpy.context.scene.collection.objects.link(obj)
    obj.parent, obj.location = parent, loc
    return obj

def aim(obj, towards):
    obj.rotation_euler = (Vector(towards) - obj.location).to_track_quat("-Z", "Y").to_euler()

def light(name, pos, energy, color, size):
    data = bpy.data.lights.new(name, "AREA")
    data.energy, data.color, data.size = energy, color, size
    obj = bpy.data.objects.new(name, data)
    bpy.context.scene.collection.objects.link(obj)
    obj.location = pos
    aim(obj, (0, 0, 1.3))

def build(cue, dest):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    s = bpy.context.scene
    green = material("Jade enamel", (.05, .44, .34), .22)
    dark = material("Ink polymer", (.012, .035, .058))
    orange = material("Apricot enamel", (.94, .35, .105))
    eye = material("Sea glass", (.14, .83, .92))
    floor = material("Blue-grey floor", (.12, .20, .28))
    root = joint("Demo root", (0, 0, 0))
    block("Body", (0, 0, 1.22), (1.0, .55, .96), green, root)
    block("Head", (0, -.02, 2.08), (.92, .6, .62), green, root)
    block("Visor", (0, -.329, 2.09), (.68, .045, .29), dark, root, .018)
    for x in (-.19, .19):
        block("Visor light", (x, -.357, 2.10), (.09, .018, .10), eye, root, .009)
    block("Chest badge", (0, -.285, 1.28), (.26,.027,.22), orange, root, .012)
    for x in (-.26, .26):
        block("Foot", (x,-.07,.17), (.39,.55,.3), dark, root)
        block("Leg", (x,0,.49), (.20,.23,.49), green, root)
    arm = joint("Demo wave arm", (-.57, 0, 1.53), root)
    block("Waving sleeve", (0,0,-.28), (.22,.24,.56), green, arm)
    block("Waving hand", (0,0,-.638), (.24,.26,.19), orange, arm)
    block("Other sleeve", (.59,0,1.23), (.21,.24,.6), green, root)
    block("Other hand", (.59,0,.855), (.22,.24,.19), orange, root)
    block("Ground", (0, 0, -.08), (200,200,.15), floor, bevel=.04)
    cam = bpy.data.objects.new("Camera", bpy.data.cameras.new("Camera"))
    s.collection.objects.link(cam)
    cam.location = (3.6,-7.5,3.0)
    aim(cam, (-.18,0,1.28))
    cam.data.type, cam.data.ortho_scale = "ORTHO", 3.9
    s.camera = cam
    s.world = bpy.data.worlds.new("Studio")
    s.world.color = (.20,.20,.20)
    light("Soft key", (-3,-4,5), 475, (1,.91,.80), 4)
    light("Sky fill", (3,-1,3), 220, (.67,.82,1), 3)
    light("Rim", (0,3,4), 320, (.74,1,.94), 2)
    s.render.engine = "CYCLES"
    s.cycles.samples = 32
    s.cycles.use_denoising = False
    s.render.resolution_x, s.render.resolution_y = 640, 520
    s.render.image_settings.file_format = "PNG"
    s.render.filepath = "//preview.png"
    s.render.fps, s.frame_start, s.frame_end = cue["fps"], 0, cue["frame_count"]-1
    for frame, shift, angle in cue["keys"]:
        root.location.x = shift
        root.keyframe_insert(data_path="location", index=0, frame=frame)
        arm.rotation_euler.y = radians(angle)
        arm.keyframe_insert(data_path="rotation_euler", index=1, frame=frame)
    for obj in (root, arm):
        action = obj.animation_data.action
        for fcurve in action.fcurves:
            for k in fcurve.keyframe_points:
                k.interpolation = "LINEAR"
    s.frame_set(cue["frame_count"] // 2)
    bpy.ops.wm.save_as_mainfile(filepath=str(dest))

def verify(cue, out):
    s = bpy.context.scene
    total = cue["frame_count"]
    if (s.frame_start,s.frame_end,s.render.fps) != (0,total-1,24):
        raise ValueError("saved clip range or FPS mismatch")
    if bpy.data.libraries or any(im.source == "FILE" and not im.packed_file for im in bpy.data.images):
        raise ValueError("unexpected external asset")
    root, arm = (bpy.data.objects[n] for n in ("Demo root","Demo wave arm"))
    for f, shift, angle in cue["keys"]:
        s.frame_set(f)
        if abs(root.location.x-shift) > 1e-5 or abs(arm.rotation_euler.y-radians(angle)) > 1e-5:
            raise ValueError(f"saved control mismatch on frame {f}")
    mid = total // 2
    s.frame_set(mid)
    if max(abs(root.location.x), abs(arm.rotation_euler.y)) < 1e-4:
        raise ValueError("saved midpoint is neutral")
    s.render.filepath = str(out/"preview.png")
    bpy.ops.render.render(write_still=True)
    (out/"check.json").write_text(json.dumps({
        "reopened": True, "frames":total,"fps":24,"neutral_endpoints":True,
        "preview_frame":mid,"mid_shift_m":root.location.x,
        "mid_wave_degrees":arm.rotation_euler.y*180/3.141592653589793,
        "no_external_assets":True},indent=2)+"\n", encoding="utf-8")

if __name__ == "__main__":
    mode, path, dest = sys.argv[sys.argv.index("--")+1:]
    cue = json.loads(Path(path).read_text(encoding="utf-8"))
    if mode == "build":
        build(cue,Path(dest))
    elif mode == "verify":
        verify(cue,Path(dest))
    else:
        raise ValueError("unknown mode")
