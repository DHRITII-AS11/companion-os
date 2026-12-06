"""Render timed 3D character dialogue clips from a Blender companion rig.

The script is invoked by Character Studio with Blender's --background --python flags.
Each clip is rendered as a numbered PNG sequence so FFmpeg can assemble exact
per-clip ordering with the separately synthesized dialogue audio.
"""
from __future__ import annotations
import argparse
import json
import math
import os
import sys

import bpy


def arguments():
    argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    parser = argparse.ArgumentParser()
    parser.add_argument("--blend", required=True)
    parser.add_argument("--clips", required=True)
    parser.add_argument("--output-dir", required=True)
    parser.add_argument("--width", type=int, default=1920)
    parser.add_argument("--height", type=int, default=1080)
    parser.add_argument("--fps", type=int, default=25)
    return parser.parse_args(argv)


def set_expression(mouth, eyes, emotion, viseme, blink):
    if mouth and mouth.data.shape_keys:
        keys = mouth.data.shape_keys.key_blocks
        for key in keys:
            if key.name.startswith("viseme_") or key.name in {"smile", "happy", "sad", "angry", "surprised", "thinking"}:
                key.value = 0.0
        target = keys.get(f"viseme_{viseme}")
        if target: target.value = 1.0
        expression = {"friendly":"smile", "happy":"happy", "excited":"happy", "sad":"sad", "angry":"angry", "surprised":"surprised", "confused":"thinking", "thinking":"thinking"}.get(emotion)
        if expression and keys.get(expression): keys[expression].value = 0.78
    for eye in eyes:
        if not eye.data.shape_keys: continue
        key = eye.data.shape_keys.key_blocks.get("blink")
        if key: key.value = 1.0 if blink else 0.0


def configure_scene(scene, width, height, fps, background):
    try: scene.render.engine = "BLENDER_EEVEE_NEXT"
    except TypeError: scene.render.engine = "BLENDER_EEVEE"
    scene.render.resolution_x = width
    scene.render.resolution_y = height
    scene.render.resolution_percentage = 100
    scene.render.fps = fps
    scene.render.image_settings.file_format = "PNG"
    scene.render.image_settings.color_mode = "RGB"
    scene.render.image_settings.color_depth = "8"
    scene.render.film_transparent = False
    scene.render.use_file_extension = True
    scene.render.filepath = "//"
    if scene.view_settings:
        try: scene.view_settings.view_transform = "AgX"
        except TypeError: pass
    floor = bpy.data.objects.get("Studio_Floor")
    colors = {"classroom":(0.32,0.42,0.56,1),"office":(0.30,0.29,0.40,1),"futuristic":(0.025,0.06,0.13,1),"outdoor":(0.20,0.39,0.25,1),"nature":(0.18,0.36,0.23,1),"home":(0.48,0.32,0.25,1),"studio":(0.28,0.27,0.36,1)}
    key = str(background).lower().split("_")[0]
    color = colors.get(key, colors["classroom"])
    if floor and floor.data.materials:
        floor.data.materials[0].diffuse_color = color
        material=floor.data.materials[0]
        if material.use_nodes and material.node_tree:
            shader=material.node_tree.nodes.get("Principled BSDF")
            if shader: shader.inputs["Base Color"].default_value=color
    if scene.world:
        scene.world.color = color[:3]
        if scene.world.use_nodes and scene.world.node_tree:
            node = scene.world.node_tree.nodes.get("Background")
            if node: node.inputs[0].default_value = color


def main():
    args = arguments()
    if args.width < 256 or args.height < 256 or args.width > 3840 or args.height > 3840 or args.width % 2 or args.height % 2:
        raise ValueError("Render dimensions must be even and between 256 and 3840")
    if args.fps not in {24,25,30,50,60}: raise ValueError("Unsupported FPS")
    bpy.ops.wm.open_mainfile(filepath=os.path.abspath(args.blend))
    scene = bpy.context.scene
    rig = bpy.data.objects.get("Companion_Rig")
    mouth = bpy.data.objects.get("Mouth_Visemes")
    if not rig or rig.type != "ARMATURE": raise RuntimeError("Companion_Rig armature not found in Blender file")
    if not scene.camera: raise RuntimeError("Companion camera is missing")
    eyes = [obj for obj in scene.objects if obj.type == "MESH" and obj.data.shape_keys and obj.data.shape_keys.key_blocks.get("blink")]
    if rig.animation_data:
        for track in rig.animation_data.nla_tracks: track.mute = True
        rig.animation_data.action = None
    if mouth and mouth.data.shape_keys and mouth.data.shape_keys.animation_data:
        for track in mouth.data.shape_keys.animation_data.nla_tracks: track.mute = True
        mouth.data.shape_keys.animation_data.action = None
    actions = {action.name: action for action in bpy.data.actions}
    gesture_actions = {"idle":"Companion_Idle","wave":"Companion_Wave","presenting":"Companion_Present","point":"Companion_Point","think":"Companion_Think","thinking":"Companion_Think"}
    with open(args.clips, "r", encoding="utf-8") as source: clips = json.load(source)
    os.makedirs(args.output_dir, exist_ok=True)
    for clip in clips:
        index = int(clip["index"])
        duration_ms = max(1, int(clip["duration_ms"]))
        frame_count = max(1, math.ceil(duration_ms * args.fps / 1000))
        clip_dir = os.path.join(args.output_dir, f"clip_{index:04d}")
        os.makedirs(clip_dir, exist_ok=True)
        gesture = str(clip.get("gesture", "idle")).lower()
        action = actions.get(gesture_actions.get(gesture, "Companion_Idle")) or actions.get("Companion_Idle")
        idle = actions.get("Companion_Idle")
        if action: rig.animation_data.action = action
        action_start = int(action.frame_range[0]) if action else 1
        action_end = int(action.frame_range[1]) if action else 120
        cues = clip.get("visemes") or [{"at_ms":0,"viseme":"rest"}]
        cue_index = 0
        for frame_index in range(frame_count):
            at_ms = frame_index * 1000.0 / args.fps
            while cue_index + 1 < len(cues) and int(cues[cue_index + 1].get("at_ms",0)) <= at_ms:
                cue_index += 1
            cue = cues[cue_index] if cues else {"viseme":"rest"}
            local_frame = action_start + frame_index
            if action == idle and idle:
                idle_start=int(idle.frame_range[0]); idle_span=max(1,int(idle.frame_range[1]-idle.frame_range[0]))
                local_frame=idle_start+(frame_index % idle_span)
            elif action and local_frame > action_end:
                if idle: rig.animation_data.action = idle
                idle_start=int(idle.frame_range[0]) if idle else 1
                idle_span=max(1,int(idle.frame_range[1]-idle.frame_range[0])) if idle else 1
                local_frame=idle_start+((frame_index-(action_end-action_start+1)) % idle_span)
            scene.frame_set(local_frame)
            blink = (frame_index % max(1,args.fps*3) in {0,1})
            set_expression(mouth, eyes, str(clip.get("emotion","neutral")), str(cue.get("viseme","rest")), blink)
            scene.render.filepath = os.path.join(clip_dir, f"frame_{frame_index:06d}.png")
            bpy.ops.render.render(write_still=True)
        print(f"Rendered clip {index}: {frame_count} frames")
    print(f"3D timeline frames rendered to {os.path.abspath(args.output_dir)}")


if __name__ == "__main__":
    main()
