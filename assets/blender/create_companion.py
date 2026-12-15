"""Generate a stylized 3D Companion OS avatar with an armature and facial viseme shape keys.

Run:
  blender --background --python assets/blender/create_companion.py -- --output assets/companion.glb

Designed for Blender 4.x. The output is a starter production asset, not a final bespoke character sculpt.
"""
from __future__ import annotations
import argparse
import math
import os
import sys
import json
import bpy
from mathutils import Vector


def arguments():
    argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", default=os.path.abspath("companion.glb"))
    parser.add_argument("--profile", default="", help="Optional JSON character identity profile")
    return parser.parse_args(argv)


def clear_scene():
    bpy.ops.object.select_all(action="SELECT")
    bpy.ops.object.delete(use_global=False)
    for datablocks in (bpy.data.meshes, bpy.data.curves, bpy.data.materials, bpy.data.cameras, bpy.data.lights, bpy.data.armatures):
        for block in list(datablocks):
            if block.users == 0: datablocks.remove(block)


def material(name, color, roughness=0.58, metallic=0.0):
    mat = bpy.data.materials.new(name)
    mat.diffuse_color = (*color, 1.0)
    mat.use_nodes = True
    bsdf = mat.node_tree.nodes.get("Principled BSDF")
    bsdf.inputs["Base Color"].default_value = (*color, 1.0)
    bsdf.inputs["Roughness"].default_value = roughness
    bsdf.inputs["Metallic"].default_value = metallic
    return mat


def sphere(name, location, scale, mat, segments=24, rings=16):
    bpy.ops.mesh.primitive_uv_sphere_add(segments=segments, ring_count=rings, location=location)
    obj = bpy.context.object; obj.name = name; obj.scale = scale
    bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
    obj.data.materials.append(mat)
    for polygon in obj.data.polygons: polygon.use_smooth = True
    return obj


def cylinder_between(name, start, end, radius, mat, vertices=16):
    a, b = Vector(start), Vector(end); direction = b - a
    bpy.ops.mesh.primitive_cylinder_add(vertices=vertices, radius=radius, depth=direction.length, location=(a + b) / 2)
    obj = bpy.context.object; obj.name = name
    obj.rotation_mode = "QUATERNION"; obj.rotation_quaternion = direction.to_track_quat("Z", "Y")
    bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
    obj.data.materials.append(mat)
    bevel = obj.modifiers.new("Soft edges", "BEVEL"); bevel.width = radius * 0.22; bevel.segments = 3
    obj.modifiers.new("Weighted normals", "WEIGHTED_NORMAL")
    return obj


def build_rig():
    arm_data = bpy.data.armatures.new("Companion_Skeleton")
    rig = bpy.data.objects.new("Companion_Rig", arm_data); bpy.context.collection.objects.link(rig)
    bpy.context.view_layer.objects.active = rig; rig.select_set(True)
    bpy.ops.object.mode_set(mode="EDIT")
    bones = {
        "root": ((0, 0, 0.05), (0, 0, 0.65), None),
        "spine": ((0, 0, 0.65), (0, 0, 1.62), "root"),
        "neck": ((0, 0, 1.62), (0, 0, 1.92), "spine"),
        "head": ((0, 0, 1.92), (0, 0, 2.65), "neck"),
    }
    for side, sign in (("L", -1), ("R", 1)):
        bones[f"upper_arm.{side}"] = ((sign*.34, 0, 1.52), (sign*.61, 0, 1.12), "spine")
        bones[f"lower_arm.{side}"] = ((sign*.61, 0, 1.12), (sign*.65, 0, .76), f"upper_arm.{side}")
        bones[f"hand.{side}"] = ((sign*.65, 0, .76), (sign*.66, 0, .59), f"lower_arm.{side}")
        # Three-segment finger chains and an opposable thumb for hand posing.
        finger_offsets = {"thumb": sign*.08, "index": sign*.035, "middle": 0.0, "ring": -sign*.035, "pinky": -sign*.07}
        for finger, offset in finger_offsets.items():
            x = sign*.66 + offset
            z0 = .66 if finger != "thumb" else .69
            z1 = .61 if finger != "thumb" else .64
            z2 = .56 if finger != "thumb" else .60
            z3 = .51 if finger != "thumb" else .56
            parent = f"hand.{side}"
            for segment, (start_z, end_z) in enumerate(((z0,z1),(z1,z2),(z2,z3)), start=1):
                name = f"finger.{finger}.{segment:02d}.{side}"
                bones[name] = ((x, -.015, start_z), (x, -.02, end_z), parent)
                parent = name
        bones[f"thigh.{side}"] = ((sign*.19, 0, .78), (sign*.21, 0, .43), "root")
        bones[f"shin.{side}"] = ((sign*.21, 0, .43), (sign*.21, 0, .14), f"thigh.{side}")
        bones[f"foot.{side}"] = ((sign*.21, 0, .14), (sign*.21, -.25, .08), f"shin.{side}")
    for name, (head, tail, parent) in bones.items():
        bone = arm_data.edit_bones.new(name); bone.head = head; bone.tail = tail
        if parent: bone.parent = arm_data.edit_bones[parent]; bone.use_connect = False

    # Animator-facing IK controls are non-deforming bones and never enter skin weights.
    for side, sign in (("L", -1), ("R", 1)):
        controls = (
            (f"CTRL_Hand_IK.{side}", (sign*.66, 0, .59), (sign*.66, -.12, .59)),
            (f"CTRL_Foot_IK.{side}", (sign*.21, -.25, .08), (sign*.21, -.37, .08)),
        )
        for name, head, tail in controls:
            control = arm_data.edit_bones.new(name)
            control.head = head; control.tail = tail
            control.use_deform = False

    bpy.ops.object.mode_set(mode="OBJECT")
    rig.show_in_front = True
    rig.data.display_type = "OCTAHEDRAL"
    for side in ("L", "R"):
        for driven_bone, control_bone in (
            (f"hand.{side}", f"CTRL_Hand_IK.{side}"),
            (f"foot.{side}", f"CTRL_Foot_IK.{side}"),
        ):
            constraint = rig.pose.bones[driven_bone].constraints.new("IK")
            constraint.name = f"IK · {driven_bone}"
            constraint.target = rig
            constraint.subtarget = control_bone
            constraint.chain_count = 3
            constraint.iterations = 32
            constraint.use_stretch = False
            # Keep authored IK available to animators without overriding the
            # existing baked/runtime gesture clips during GLB export.
            constraint.mute = True
    return rig, bones


def nearest_segment_weights(mesh_obj, rig, bone_segments):
    script_dir = os.path.dirname(os.path.abspath(__file__))
    if script_dir not in sys.path:
        sys.path.insert(0, script_dir)
    from rigging_weights import smooth_segment_weights

    # Only deform bones participate; animator controls remain weight-free.
    deform_segments = {
        name: (head, tail)
        for name, (head, tail, _parent) in bone_segments.items()
    }
    groups = {
        name: mesh_obj.vertex_groups.new(name=name)
        for name in deform_segments
    }
    for vertex in mesh_obj.data.vertices:
        influences = smooth_segment_weights(
            tuple(vertex.co),
            deform_segments,
            max_influences=4,
            falloff=0.18,
        )
        for name, weight in influences:
            groups[name].add([vertex.index], weight, "REPLACE")
    modifier = mesh_obj.modifiers.new("Companion Armature · smooth weights", "ARMATURE")
    modifier.object = rig
    mesh_obj.parent = rig


def parent_to_bone(obj, rig, bone_name):
    world = obj.matrix_world.copy(); obj.parent = rig; obj.parent_type = "BONE"; obj.parent_bone = bone_name; obj.matrix_world = world


def hex_rgb(value, fallback):
    try:
        value = str(value).lstrip("#")
        if len(value) != 6: return fallback
        return tuple(int(value[index:index+2], 16) / 255 for index in (0, 2, 4))
    except (TypeError, ValueError): return fallback


def add_eye_expression_keys(eye, side):
    """Add animator/runtime eye-shape targets in the eye mesh's local space."""
    basis = eye.data.shape_keys.key_blocks["Basis"]
    for name, scale_x, scale_z, shift_z in (
        ("happy", 1.02, .78, -.004),
        ("sad", 1.0, .88, -.006),
        ("angry", 1.02, .76, -.004),
        ("surprised", 1.04, 1.22, .006),
        ("thinking", 1.0, .9, 0.0),
        ("smile", 1.02, .82, -.003),
    ):
        key = eye.shape_key_add(name=name)
        for index, vertex in enumerate(key.data):
            source = basis.data[index].co
            vertex.co.x = source.x * scale_x
            vertex.co.y = source.y
            vertex.co.z = source.z * scale_z + shift_z


def add_brow_expression_keys(brow, side, sign):
    """Create subtle expression-driven brow poses without extra rig bones."""
    basis = brow.shape_key_add(name="Basis")
    world_offsets = {
        "happy": (0.0, 0.0, .008),
        "sad": (sign * .004, 0.0, .012),
        "angry": (-sign * .012, 0.0, -.012),
        "surprised": (0.0, 0.0, .024),
        "thinking": (sign * .006, 0.0, .012),
        "smile": (0.0, 0.0, .006),
    }
    inverse_rotation = brow.rotation_quaternion.inverted()
    for name, offset in world_offsets.items():
        key = brow.shape_key_add(name=name)
        local_offset = inverse_rotation @ Vector(offset)
        for index, vertex in enumerate(key.data):
            vertex.co = basis.data[index].co + local_offset


def validate_facial_expression_targets(mouth, facial_meshes):
    """Require the full runtime expression contract before the asset is exported."""
    required = {"smile", "happy", "sad", "angry", "surprised", "thinking", "blink"}
    available = set()
    for obj in [mouth, *facial_meshes]:
        shape_keys = obj.data.shape_keys
        if shape_keys:
            available.update(key.name for key in shape_keys.key_blocks)
    missing = sorted(required - available)
    if missing:
        raise RuntimeError("Missing facial expression morph targets: " + ", ".join(missing))


def make_body(rig, bone_segments, profile=None):
    profile = profile or {}
    palette = profile.get("palette", ["#83b9c8", "#263348"])
    outfit_color = hex_rgb(palette[0] if palette else "#83b9c8", (0.24, 0.57, 0.61))
    hair_description = str(profile.get("hair", "midnight blue")).lower()
    hair_colors = {"blue":(0.055,0.085,0.15),"black":(0.025,0.03,0.05),"pink":(0.68,0.28,0.48),"purple":(0.28,0.16,0.42),"blonde":(0.72,0.53,0.22),"white":(0.78,0.82,0.88),"red":(0.48,0.08,0.08),"brown":(0.28,0.14,0.08)}
    hair_color = next((color for key,color in hair_colors.items() if key in hair_description), (0.055,0.085,0.15))
    eye_description = str(profile.get("eyes", "violet")).lower()
    eye_colors = {"violet":(0.34,0.19,0.62),"purple":(0.34,0.19,0.62),"blue":(0.08,0.34,0.68),"green":(0.08,0.48,0.32),"brown":(0.28,0.13,0.06),"amber":(0.64,0.34,0.06),"gray":(0.34,0.42,0.48)}
    iris_color = next((color for key,color in eye_colors.items() if key in eye_description), (0.10,0.43,0.55))
    style = str(profile.get("style", "anime")).lower()
    presentation = str(profile.get("presentation", "feminine")).lower()
    outfit_description = str(profile.get("outfit", "tutor outfit")).lower()
    proportions = profile.get("proportions", {}) if isinstance(profile.get("proportions", {}), dict) else {}
    shoulder_width = float(proportions.get("shoulder_width", .47 if presentation == "masculine" else .43))
    waist_width = float(proportions.get("waist_width", .33 if presentation == "masculine" else .29))
    shoulder_width = max(.36, min(.58, shoulder_width))
    waist_width = max(.24, min(.40, waist_width))
    head_shape = str(profile.get("face_shape", "soft_oval")).lower()
    skin_color = hex_rgb(profile.get("skin_tone", "#D9A58F"), (0.82, 0.57, 0.47))
    accent_color = hex_rgb(palette[1] if len(palette) > 1 else "#263348", (0.10, 0.17, 0.27))
    trim_color = hex_rgb(palette[2] if len(palette) > 2 else "#D8B76A", (0.72, 0.56, 0.30))
    skin = material("Skin · profile tone", skin_color, .72)
    cloth = material("Outfit · profile palette", outfit_color, .46)
    dark_cloth = material("Outfit · deep accent", accent_color, .58)
    trim = material("Outfit · trim", trim_color, .32, .18)
    hair = material("Hair · profile identity", hair_color, .5)
    eye_white = material("Eyes · warm white", (0.96, 0.97, 0.95), .28)
    iris = material("Iris · profile color", iris_color, .25)
    pupil = material("Pupil", (0.012, 0.025, 0.04), .18)
    highlight = material("Eye highlight", (1.0, 1.0, 1.0), .12)
    mouth_mat = material("Mouth interior", (0.16, 0.035, 0.055), .8)
    parts = []
    # Main silhouette and outfit.
    parts += [sphere("Torso", (0, 0, 1.22), (shoulder_width, .27, .59), cloth)]
    parts += [sphere("Waist", (0, 0, .78), (waist_width, .23, .25), dark_cloth)]
    if "dress" in outfit_description or "skirt" in outfit_description:
        parts += [sphere("Outfit.Skirt", (0, .015, .82), (.39, .29, .30), cloth, 32, 20)]
    if "coat" in outfit_description or "long jacket" in outfit_description:
        parts += [sphere("Outfit.LongCoat", (0, .035, 1.08), (.46, .30, .56), cloth, 32, 20)]
    if "hoodie" in outfit_description:
        parts += [sphere("Outfit.Hood", (0, .16, 1.68), (.22, .18, .20), dark_cloth, 24, 16)]
    if "uniform" in outfit_description or "suit" in outfit_description or "tie" in outfit_description:
        parts += [sphere("Outfit.Tie", (0, -.292, 1.38), (.045, .025, .20), dark_cloth, 16, 12)]
    parts += [sphere("Neck", (0, 0, 1.76), (.14, .14, .20), skin)]
    head_scale = (0.46, .37, .54) if style in {"anime", "cartoon", "semi_realistic_anime"} else (.43, .36, .52)
    if head_shape in {"heart", "tapered"}:
        head_scale = (head_scale[0] * .96, head_scale[1], head_scale[2] * 1.02)
    elif head_shape in {"round", "soft_round"}:
        head_scale = (head_scale[0] * 1.04, head_scale[1] * 1.02, head_scale[2] * .96)
    parts += [sphere("Head", (0, -.005, 2.25), head_scale, skin, 48, 32)]
    # Secondary facial volumes create a softer cheek/jaw transition and reduce the primitive-sphere look.
    parts += [sphere("Jaw.Chin", (0, -.095, 2.015), (.255, .285, .205), skin, 32, 20)]
    for side, sign in (("L", -1), ("R", 1)):
        parts += [sphere(f"Cheek.{side}", (sign*.255, -.255, 2.16), (.125, .105, .115), skin, 24, 16)]
    # Outfit details create a readable stylized silhouette rather than a plain torso sphere.
    parts += [sphere("Collar.L", (-.105, -.245, 1.66), (.12, .045, .15), cloth)]
    parts += [sphere("Collar.R", (.105, -.245, 1.66), (.12, .045, .15), cloth)]
    parts += [sphere("Jacket.Lapel.L", (-.17, -.257, 1.42), (.11, .045, .31), dark_cloth)]
    parts += [sphere("Jacket.Lapel.R", (.17, -.257, 1.42), (.11, .045, .31), dark_cloth)]
    parts += [sphere("Waist.Belt", (0, -.235, .84), (.27, .045, .055), dark_cloth)]
    parts += [sphere("Belt.Buckle", (0, -.282, .84), (.055, .025, .055), trim)]
    # Tailored seams, shoulder piping and a small chest insignia add readable garment construction.
    for side, sign in (("L", -1), ("R", 1)):
        parts += [cylinder_between(f"Jacket.Piping.{side}", (sign*.255, -.278, 1.55), (sign*.29, -.278, 1.03), .012, trim, 10)]
        parts += [sphere(f"Shoulder.Trim.{side}", (sign*.39, -.17, 1.53), (.145, .035, .035), trim, 16, 10)]
    parts += [sphere("Chest.Insignia", (0, -.298, 1.54), (.065, .018, .065), trim, 20, 12)]
    for button_z in (1.38, 1.23, 1.08):
        parts.append(sphere(f"Jacket.Button.{button_z}", (0, -.286, button_z), (.025, .018, .025), material("Button", (.88,.77,.52), .35, .15), 12, 8))
    # Arms, legs and hands as connected, overlapping segments.
    for side, sign in (("L", -1), ("R", 1)):
        parts += [sphere(f"Shoulder.{side}", (sign*.37, 0, 1.48), (.19, .20, .20), cloth)]
        parts += [cylinder_between(f"UpperArm.{side}", (sign*.40, 0, 1.45), (sign*.61, 0, 1.12), .105, skin)]
        parts += [sphere(f"Elbow.{side}", (sign*.61, 0, 1.11), (.105, .105, .105), skin)]
        parts += [cylinder_between(f"Forearm.{side}", (sign*.61, 0, 1.10), (sign*.65, 0, .77), .085, skin)]
        parts += [sphere(f"Palm.{side}", (sign*.66, -.005, .68), (.105, .09, .13), skin)]
        finger_offsets = {"thumb": sign*.08, "index": sign*.035, "middle": 0.0, "ring": -sign*.035, "pinky": -sign*.07}
        for finger, offset in finger_offsets.items():
            x = sign*.66 + offset
            z0 = .66 if finger != "thumb" else .69
            z1 = .61 if finger != "thumb" else .64
            z2 = .56 if finger != "thumb" else .60
            z3 = .51 if finger != "thumb" else .56
            radius = .025 if finger != "thumb" else .029
            parts += [cylinder_between(f"Finger.{finger}.01.{side}", (x, -.015, z0), (x, -.02, z1), radius, skin, 12)]
            parts += [sphere(f"FingerJoint.{finger}.01.{side}", (x, -.02, z1), (radius, radius, radius), skin, 12, 8)]
            parts += [cylinder_between(f"Finger.{finger}.02.{side}", (x, -.02, z1), (x, -.025, z2), radius*.92, skin, 12)]
            parts += [sphere(f"FingerJoint.{finger}.02.{side}", (x, -.025, z2), (radius*.92, radius*.92, radius*.92), skin, 12, 8)]
            parts += [cylinder_between(f"Finger.{finger}.03.{side}", (x, -.025, z2), (x, -.03, z3), radius*.82, skin, 12)]
            parts += [sphere(f"Fingertip.{finger}.{side}", (x, -.03, z3), (radius*.9, radius*.9, radius*.9), skin, 12, 8)]
        parts += [cylinder_between(f"Thigh.{side}", (sign*.18, 0, .80), (sign*.21, 0, .43), .15, dark_cloth)]
        parts += [sphere(f"Knee.{side}", (sign*.21, 0, .42), (.13, .13, .13), dark_cloth)]
        parts += [cylinder_between(f"Shin.{side}", (sign*.21, 0, .40), (sign*.21, 0, .13), .105, skin)]
        parts += [sphere(f"Shoe.{side}", (sign*.21, -.12, .10), (.14, .27, .10), dark_cloth)]
    # Apply all transforms and join into one skinned body mesh.
    for obj in parts:
        bpy.context.view_layer.objects.active = obj; obj.select_set(True)
        bpy.ops.object.transform_apply(location=True, rotation=True, scale=True)
        obj.select_set(False)
    bpy.ops.object.select_all(action="DESELECT")
    for obj in parts: obj.select_set(True)
    bpy.context.view_layer.objects.active = parts[0]
    bpy.ops.object.join()
    body = bpy.context.object; body.name = "Companion_Body_Skinned"
    nearest_segment_weights(body, rig, bone_segments)
    # Hair cap and locks follow the head bone.
    hair_cap = sphere("Hair_Cap", (0, .005, 2.48), (.455, .385, .36), hair, 32, 20); parent_to_bone(hair_cap, rig, "head")
    # Forelock strands and side locks follow the head bone; curly profiles get extra curls.
    for index, x in enumerate((-.22, -.11, 0.0, .11, .22)):
        bang = sphere(f"Hair_Bang.{index}", (x, -.285, 2.48 - abs(x)*.25), (.095, .10, .23 if "long" in hair_description else .16), hair, 16, 12)
        bang.rotation_euler[1] = x * .35; parent_to_bone(bang, rig, "head")
    facial_expression_meshes = []
    for side, sign in (("L", -1), ("R", 1)):
        lock_length = .50 if "long" in hair_description else (.34 if "bob" in hair_description else .25)
        lock = sphere(f"Hair_Lock.{side}", (sign*.34, -.10, 2.18), (.14, .20, lock_length), hair, 28, 18); parent_to_bone(lock, rig, "head")
        if "ponytail" in hair_description:
            pony = sphere(f"Hair_Ponytail.{side}", (sign*.12, .22, 2.28), (.15, .22, .42), hair, 24, 16)
            pony.rotation_euler[1] = sign * -.18
            parent_to_bone(pony, rig, "head")
        if "curl" in hair_description:
            for curl_index in range(3):
                curl = sphere(f"Hair_Curl.{side}.{curl_index}", (sign*(.36 + curl_index*.035), -.07, 2.42-curl_index*.15), (.105,.13,.11), hair, 16, 12)
                parent_to_bone(curl, rig, "head")
        eye = sphere(f"EyeWhite.{side}", (sign*.17, -.326, 2.29), (.105, .055, .145), eye_white, 24, 16); parent_to_bone(eye, rig, "head")
        eye.shape_key_add(name="Basis")
        blink = eye.shape_key_add(name="blink")
        for vertex in blink.data: vertex.co.z *= .12
        add_eye_expression_keys(eye, side)
        facial_expression_meshes.append(eye)
        iris_obj = sphere(f"Iris.{side}", (sign*.17, -.375, 2.285), (.066, .025, .094), iris); parent_to_bone(iris_obj, rig, "head")
        pupil_obj = sphere(f"Pupil.{side}", (sign*.17, -.397, 2.28), (.034, .016, .061), pupil); parent_to_bone(pupil_obj, rig, "head")
        glint = sphere(f"EyeGlint.{side}", (sign*.15, -.412, 2.32), (.018, .01, .024), highlight, 12, 8); parent_to_bone(glint, rig, "head")
        brow = cylinder_between(f"Eyebrow.{side}", (sign*.08, -.34, 2.49), (sign*.26, -.32, 2.47), .025, hair, 12)
        add_brow_expression_keys(brow, side, sign)
        facial_expression_meshes.append(brow)
        parent_to_bone(brow, rig, "head")
        upper_lid = cylinder_between(f"Eyelid.Upper.{side}", (sign*.075, -.371, 2.39), (sign*.265, -.371, 2.39), .014, skin, 12); parent_to_bone(upper_lid, rig, "head")
        lower_lid = cylinder_between(f"Eyelid.Lower.{side}", (sign*.08, -.369, 2.19), (sign*.26, -.369, 2.19), .009, skin, 12); parent_to_bone(lower_lid, rig, "head")
        ear = sphere(f"Ear.{side}", (sign*.425, -.005, 2.25), (.075,.10,.12), skin, 16, 12); parent_to_bone(ear, rig, "head")
    nose_bridge = sphere("Nose.Bridge", (0, -.325, 2.245), (.035, .045, .095), skin, 20, 14); parent_to_bone(nose_bridge, rig, "head")
    nose = sphere("Nose", (0, -.36, 2.19), (.052,.068,.052), skin, 20, 14); parent_to_bone(nose, rig, "head")
    # A separate mouth mesh with named viseme morph targets for the browser runtime.
    mouth = sphere("Mouth_Visemes", (0, -.355, 2.105), (.082, .025, .035), mouth_mat, 24, 12)
    basis = mouth.shape_key_add(name="Basis")
    for name, sx, sz, shift in (("viseme_aa", .78, 2.8, 0), ("viseme_ee", 1.55, .65, 0), ("viseme_oh", .72, 2.1, 0), ("viseme_fv", 1.1, .45, -.006), ("viseme_mbp", .9, .12, 0), ("viseme_rest", 1.0, .18, 0), ("smile", 1.25, .55, .008), ("happy", 1.28, .62, .012), ("sad", .92, .42, -.012), ("angry", .92, .24, -.008), ("surprised", .82, 2.7, 0), ("thinking", .95, .3, -.004)):
        key = mouth.shape_key_add(name=name)
        for index, vertex in enumerate(key.data):
            source = basis.data[index].co
            vertex.co.x = source.x * sx
            vertex.co.y = source.y
            vertex.co.z = source.z * sz + shift
    parent_to_bone(mouth, rig, "head")
    # Subtle upper/lower lip volumes remain separate from the animated mouth cavity.
    upper_lip = sphere("Lip.Upper", (0, -.374, 2.125), (.073, .012, .012), skin, 20, 10); parent_to_bone(upper_lip, rig, "head")
    lower_lip = sphere("Lip.Lower", (0, -.373, 2.085), (.062, .012, .010), skin, 20, 10); parent_to_bone(lower_lip, rig, "head")
    validate_facial_expression_targets(mouth, facial_expression_meshes)
    return body, mouth


def validate_rig(rig, body, bone_segments):
    """Fail the asset build if the deform skeleton, IK controls or skin weights regress."""
    required_bones = {
        "root", "spine", "neck", "head",
        "upper_arm.L", "lower_arm.L", "hand.L",
        "upper_arm.R", "lower_arm.R", "hand.R",
        "thigh.L", "shin.L", "foot.L",
        "thigh.R", "shin.R", "foot.R",
    }
    missing = sorted(required_bones - set(rig.data.bones.keys()))
    if missing:
        raise RuntimeError("Rig is missing required deform bones: " + ", ".join(missing))

    for side in ("L", "R"):
        for control_name in (f"CTRL_Hand_IK.{side}", f"CTRL_Foot_IK.{side}"):
            control = rig.data.bones.get(control_name)
            if control is None or control.use_deform:
                raise RuntimeError(f"IK control {control_name} must exist and be non-deforming")
        for driven_name in (f"hand.{side}", f"foot.{side}"):
            constraints = [item for item in rig.pose.bones[driven_name].constraints if item.type == "IK"]
            if not constraints or constraints[0].target != rig:
                raise RuntimeError(f"{driven_name} is missing its armature IK constraint")

    group_names = {group.name for group in body.vertex_groups}
    if set(bone_segments) - group_names:
        raise RuntimeError("Skinned body is missing deform vertex groups")
    for vertex in body.data.vertices:
        weights = [item.weight for item in vertex.groups if item.weight > 0.0]
        if not weights:
            raise RuntimeError(f"Vertex {vertex.index} has no skin weights")
        if len(weights) > 4:
            raise RuntimeError(f"Vertex {vertex.index} exceeds four skin influences")
        if abs(sum(weights) - 1.0) > 1e-4:
            raise RuntimeError(f"Vertex {vertex.index} weights are not normalized")


def author_pose_action(rig, action_name, pose_frames):
    """Author a deterministic multi-joint body action with neutralized omitted channels."""
    rig.animation_data_create()
    action = bpy.data.actions.new(action_name)
    rig.animation_data.action = action
    animated_bones = sorted({
        bone_name
        for _frame, pose in pose_frames
        for bone_name in pose
    })
    for frame, pose in pose_frames:
        bpy.context.scene.frame_set(frame)
        for bone_name in animated_bones:
            bone = rig.pose.bones.get(bone_name)
            if bone is None:
                raise RuntimeError(f"Animation {action_name} references missing bone {bone_name}")
            bone.rotation_mode = "XYZ"
            bone.rotation_euler = pose.get(bone_name, (0.0, 0.0, 0.0))
            bone.keyframe_insert(
                data_path="rotation_euler",
                frame=frame,
                group=bone_name,
            )
    action.use_fake_user = True
    return action


def finger_pose(side, curl=0.0, extended=()):
    """Return finger-chain rotations; selected fingers remain extended for pointing."""
    pose = {}
    extended = set(extended)
    for finger in ("thumb", "index", "middle", "ring", "pinky"):
        amount = 0.0 if finger in extended else curl
        for segment, multiplier in ((1, 0.75), (2, 1.0), (3, 1.15)):
            pose[f"finger.{finger}.{segment:02d}.{side}"] = (amount * multiplier, 0.0, 0.0)
    return pose


def animate_idle(rig, mouth):
    bpy.context.scene.frame_start = 1
    bpy.context.scene.frame_end = 40
    author_pose_action(rig, "Companion_Idle", [
        (1, {
            "head": (0.0, 0.0, 0.0), "spine": (0.0, 0.0, 0.0),
            "upper_arm.L": (0.0, 0.0, 0.0), "upper_arm.R": (0.0, 0.0, 0.0),
        }),
        (20, {
            "head": (0.0, 0.025, 0.0), "spine": (0.018, 0.0, 0.0),
            "upper_arm.L": (0.0, 0.0, 0.012), "upper_arm.R": (0.0, 0.0, -0.012),
        }),
        (40, {
            "head": (0.0, 0.0, 0.0), "spine": (0.0, 0.0, 0.0),
            "upper_arm.L": (0.0, 0.0, 0.0), "upper_arm.R": (0.0, 0.0, 0.0),
        }),
    ])

    # The mouth clip remains a morph-weight animation consumed by the existing speech runtime.
    mouth.data.shape_keys.animation_data_create()
    talk = bpy.data.actions.new("Companion_Talk_Demo")
    mouth.data.shape_keys.animation_data.action = talk
    key = mouth.data.shape_keys.key_blocks.get("viseme_aa")
    for frame, value in ((1, 0.0), (8, 0.9), (14, 0.1), (20, 0.0)):
        key.value = value
        key.keyframe_insert(data_path="value", frame=frame)
    talk.use_fake_user = True


def author_gesture_actions(rig):
    """Create the named runtime gestures with articulated arms, hands, head and torso."""
    wave_start = {"upper_arm.R": (0.0, -0.82, 0.0), "lower_arm.R": (0.28, 0.0, 0.0),
                  "hand.R": (0.0, 0.08, 0.0), "head": (0.0, 0.035, 0.0)}
    wave_left = {"upper_arm.R": (0.0, -0.82, 0.0), "lower_arm.R": (0.28, 0.0, 0.0),
                 "hand.R": (0.0, -0.24, 0.0), "head": (0.0, 0.035, 0.0)}
    wave_right = {"upper_arm.R": (0.0, -0.82, 0.0), "lower_arm.R": (0.28, 0.0, 0.0),
                  "hand.R": (0.0, 0.24, 0.0), "head": (0.0, 0.035, 0.0)}
    for pose in (wave_start, wave_left, wave_right):
        pose.update(finger_pose("R", 0.04))
    author_pose_action(rig, "Companion_Wave", [
        (1, {"head": (0.0, 0.0, 0.0), "upper_arm.R": (0.0, 0.0, 0.0),
             "lower_arm.R": (0.0, 0.0, 0.0), "hand.R": (0.0, 0.0, 0.0), **finger_pose("R")}),
        (8, wave_start), (14, wave_left), (20, wave_right), (26, wave_left),
        (32, {"head": (0.0, 0.0, 0.0), "upper_arm.R": (0.0, 0.0, 0.0),
              "lower_arm.R": (0.0, 0.0, 0.0), "hand.R": (0.0, 0.0, 0.0), **finger_pose("R")}),
    ])

    present_open = {
        "spine": (0.025, 0.0, 0.0), "upper_arm.L": (0.0, 0.38, 0.0),
        "lower_arm.L": (0.24, 0.0, 0.0), "hand.L": (0.0, -0.08, 0.0),
        "upper_arm.R": (0.0, -0.38, 0.0), "lower_arm.R": (0.24, 0.0, 0.0),
        "hand.R": (0.0, 0.08, 0.0), "head": (0.0, -0.025, 0.0),
        **finger_pose("L", 0.02), **finger_pose("R", 0.02),
    }
    author_pose_action(rig, "Companion_Present", [
        (1, {"spine": (0.0, 0.0, 0.0), "head": (0.0, 0.0, 0.0)}),
        (12, present_open), (28, present_open),
        (40, {"spine": (0.0, 0.0, 0.0), "head": (0.0, 0.0, 0.0)}),
    ])

    point_pose = {
        "spine": (0.015, 0.0, 0.0), "upper_arm.R": (0.0, -0.76, 0.0),
        "lower_arm.R": (0.12, 0.0, 0.0), "hand.R": (0.0, 0.12, 0.0),
        **finger_pose("R", 0.78, extended=("index",)),
    }
    author_pose_action(rig, "Companion_Point", [
        (1, {"spine": (0.0, 0.0, 0.0), "upper_arm.R": (0.0, 0.0, 0.0),
             "lower_arm.R": (0.0, 0.0, 0.0), "hand.R": (0.0, 0.0, 0.0), **finger_pose("R")}),
        (10, point_pose), (28, point_pose),
        (40, {"spine": (0.0, 0.0, 0.0), "upper_arm.R": (0.0, 0.0, 0.0),
              "lower_arm.R": (0.0, 0.0, 0.0), "hand.R": (0.0, 0.0, 0.0), **finger_pose("R")}),
    ])

    think_pose = {
        "spine": (0.025, 0.0, 0.0), "head": (0.0, 0.16, 0.0),
        "upper_arm.L": (0.0, 0.48, 0.0), "lower_arm.L": (-0.58, 0.0, 0.0),
        "hand.L": (-0.18, 0.0, 0.0), **finger_pose("L", 0.22),
    }
    author_pose_action(rig, "Companion_Think", [
        (1, {"spine": (0.0, 0.0, 0.0), "head": (0.0, 0.0, 0.0),
             "upper_arm.L": (0.0, 0.0, 0.0), "lower_arm.L": (0.0, 0.0, 0.0),
             "hand.L": (0.0, 0.0, 0.0), **finger_pose("L")}),
        (12, think_pose), (30, think_pose),
        (40, {"spine": (0.0, 0.0, 0.0), "head": (0.0, 0.0, 0.0),
              "upper_arm.L": (0.0, 0.0, 0.0), "lower_arm.L": (0.0, 0.0, 0.0),
              "hand.L": (0.0, 0.0, 0.0), **finger_pose("L")}),
    ])


def setup_scene():
    scene = bpy.context.scene
    scene.render.engine = "BLENDER_EEVEE_NEXT" if "BLENDER_EEVEE_NEXT" in bpy.types.RenderSettings.bl_rna.properties["engine"].enum_items.keys() else "BLENDER_EEVEE"
    scene.render.resolution_x = 900; scene.render.resolution_y = 900; scene.render.resolution_percentage = 100
    scene.render.image_settings.file_format = "PNG"
    scene.world.color = (.035, .05, .075)
    bpy.ops.object.camera_add(location=(3.8, -7.5, 2.45))
    camera = bpy.context.object; camera.name = "Companion_Camera"
    camera.rotation_euler = (Vector((0, 0, 1.42)) - camera.location).to_track_quat("-Z", "Y").to_euler()
    camera.data.lens = 52; scene.camera = camera
    for name, location, energy, size in (("Key", (3, -4, 5), 650, 4), ("Fill", (-4, -2, 2.8), 380, 4), ("Rim", (0, 3, 4), 700, 3)):
        bpy.ops.object.light_add(type="AREA", location=location)
        light = bpy.context.object; light.name = name; light.data.energy = energy; light.data.shape = "DISK"; light.data.size = size
        light.rotation_euler = (Vector((0, 0, 1.4)) - light.location).to_track_quat("-Z", "Y").to_euler()
    bpy.ops.mesh.primitive_plane_add(size=200, location=(0, 0, 0))
    floor = bpy.context.object; floor.name = "Studio_Floor"; floor.data.materials.append(material("Studio floor", (.035, .055, .075), .9))
    scene.render.filepath = os.path.abspath("companion_preview.png")
    scene.view_settings.view_transform = "AgX"


def main():
    args = arguments(); clear_scene()
    profile = {}
    if args.profile and os.path.isfile(args.profile):
        with open(args.profile, "r", encoding="utf-8") as source:
            profile = json.load(source)
    rig, bones = build_rig()
    body, mouth = make_body(rig, bones, profile)
    validate_rig(rig, body, bones)
    animate_idle(rig, mouth)
    setup_scene()
    author_gesture_actions(rig)
    rig.animation_data.action = bpy.data.actions.get("Companion_Idle")
    # Export every reusable action as an NLA strip; otherwise GLB may only retain the active action.
    rig.animation_data.action = None
    for action in list(bpy.data.actions):
        if action.name.startswith("Companion_") and action.name != "Companion_Talk_Demo":
            track = rig.animation_data.nla_tracks.new(); track.name = action.name
            strip = track.strips.new(action.name, int(action.frame_range[0]), action)
            strip.blend_type = "REPLACE"; strip.extrapolation = "NOTHING"
    shape_keys = mouth.data.shape_keys
    if shape_keys and shape_keys.animation_data:
        shape_keys.animation_data.action = None
        for action in list(bpy.data.actions):
            if action.name == "Companion_Talk_Demo":
                track = shape_keys.animation_data.nla_tracks.new(); track.name = action.name
                track.strips.new(action.name, int(action.frame_range[0]), action)
    bpy.ops.object.select_all(action="DESELECT")
    rig.select_set(True)
    for obj in bpy.context.scene.objects:
        if obj.type == "MESH" and obj.name != "Studio_Floor": obj.select_set(True)
    bpy.context.view_layer.objects.active = rig
    os.makedirs(os.path.dirname(os.path.abspath(args.output)), exist_ok=True)
    blend_path = os.path.splitext(os.path.abspath(args.output))[0] + ".blend"
    bpy.ops.wm.save_as_mainfile(filepath=blend_path)
    bpy.ops.export_scene.gltf(filepath=os.path.abspath(args.output), export_format="GLB", export_animations=True,
                              export_skins=True, export_morph=True, export_nla_strips=True, use_selection=True, export_apply=False, export_materials="EXPORT")
    print(f"Companion asset exported: {os.path.abspath(args.output)}")
    print(f"Blender source saved: {blend_path}")


if __name__ == "__main__":
    main()
