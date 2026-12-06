# Companion avatar source generator

`create_companion.py` is a Blender 4.x Python scene generator for the initial stylized 3D companion asset. It builds a mesh-based humanoid, a named skeletal armature, nearest-segment vertex weights, a separate facial mesh with named viseme shape keys, eye blink keys, an idle animation and a short talk demonstration action. It saves both the editable `.blend` scene and a `.glb` export.

## Generate the asset

From the project root, with Blender 4.x installed:

```bash
blender --background --python assets/blender/create_companion.py -- --output assets/companion.glb
```

The GLB can then be loaded in the Companion panel using **Load GLB / glTF**. The facial mesh exposes `viseme_aa`, `viseme_ee`, `viseme_oh`, `viseme_fv`, `viseme_mbp`, `viseme_rest` and `smile`; eye meshes expose `blink` shape keys. The web renderer will animate matching morph-target names when the browser speech boundary events fire.

## Asset boundary

This is a procedural starter character and rig, not a bespoke production-quality anime sculpt. Blender is not bundled with the application and was not installed in the implementation environment, so the script was syntax-checked but not executed/rendered here. Inspect weights, facial proportions, topology, action export and GLB playback in Blender before using it as a release asset. Refine the model and rig in the saved `.blend` file.
