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


## Phase 2 — editable character modeling profile

The current model generator is the single WS-01 source of truth. The editable profile at
`assets/blender/character_profile.json` supplies the character's visual parameters to
the same Blender scene generator; it does not create a second renderer or asset pipeline.

The profile currently defines a **draft, unlocked** semi-realistic anime direction,
soft-oval face, warm skin tone, long midnight-blue hair, violet eyes, academy jacket,
and a muted teal/navy/gold palette. These values are editable modeling inputs, not a
final identity approval.

The Phase 2 generator adds a more developed facial silhouette (jaw/chin and cheek
volumes), eyelid and lip geometry, layered hair options, tailored garment piping and
trim, chest insignia, and profile-driven skin, accent and trim materials. The generated
GLB remains compatible with the existing armature, facial morph targets and animation
clip names.

CI validates the profile before Blender generation and records its non-locked identity
metadata in the SHA-256 asset manifest. To render a different draft identity locally:

```bash
blender --background --python assets/blender/create_companion.py -- \
  --output assets/companion.glb --profile assets/blender/character_profile.json
```

Physical appearance review and final identity lock are intentionally deferred to the
final approval pass; implementation does not imply that the draft is approved.
