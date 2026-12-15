"""Regression tests for the exported facial-expression morph contract."""
import unittest

from validate_companion_glb import (
    REQUIRED_BODY_CHANNELS,
    REQUIRED_CHARACTER_NODES,
    REQUIRED_CLIPS,
    REQUIRED_EXPRESSIONS,
    REQUIRED_VISEMES,
    validate,
)


def valid_character_document():
    targets = sorted(REQUIRED_VISEMES | REQUIRED_EXPRESSIONS)
    bone_names = set().union(*REQUIRED_BODY_CHANNELS.values())
    node_names = sorted(REQUIRED_CHARACTER_NODES | bone_names)
    nodes = [
        {"name": name, "extras": {"targetNames": targets}}
        for name in node_names
    ]
    node_index = {name: index for index, name in enumerate(node_names)}
    animations = []
    for name in sorted(REQUIRED_CLIPS):
        if name == "Companion_Talk_Demo":
            channels = [{
                "sampler": 0,
                "target": {"node": node_index["Mouth_Visemes"], "path": "weights"},
            }]
        else:
            channels = [
                {"sampler": 0, "target": {"node": node_index[bone], "path": "rotation"}}
                for bone in sorted(REQUIRED_BODY_CHANNELS[name])
            ]
        animations.append({
            "name": name,
            "samplers": [{"input": 0, "output": 1}],
            "channels": channels,
        })
    return {
        "asset": {"version": "2.0"},
        "meshes": [{"extras": {"targetNames": targets}}],
        "nodes": nodes,
        "skins": [{"name": "Companion_Skeleton"}],
        "animations": animations,
    }


class FacialExpressionContractTests(unittest.TestCase):
    def test_complete_expression_and_viseme_contract_passes(self):
        self.assertEqual(validate(valid_character_document()), [])

    def test_missing_expression_target_is_reported(self):
        document = valid_character_document()
        document["meshes"][0]["extras"]["targetNames"].remove("angry")
        errors = validate(document)
        self.assertTrue(any(
            "missing facial expression morph targets: angry" in error
            for error in errors
        ))

    def test_missing_blink_target_is_reported(self):
        document = valid_character_document()
        document["meshes"][0]["extras"]["targetNames"].remove("blink")
        errors = validate(document)
        self.assertTrue(any(
            "missing facial expression morph targets: blink" in error
            for error in errors
        ))

    def test_viseme_regression_remains_independently_reported(self):
        document = valid_character_document()
        document["meshes"][0]["extras"]["targetNames"].remove("viseme_aa")
        errors = validate(document)
        self.assertTrue(any("missing facial viseme morph targets" in error for error in errors))

    def test_body_clip_requires_each_expected_joint_channel(self):
        document = valid_character_document()
        wave = next(item for item in document["animations"] if item["name"] == "Companion_Wave")
        hand_node = next(index for index, node in enumerate(document["nodes"]) if node["name"] == "hand.R")
        wave["channels"] = [
            channel for channel in wave["channels"]
            if channel["target"]["node"] != hand_node
        ]
        errors = validate(document)
        self.assertTrue(any("animation Companion_Wave is missing body channels: hand.R" in error for error in errors))

    def test_talk_demo_requires_mouth_weight_channel(self):
        document = valid_character_document()
        talk = next(item for item in document["animations"] if item["name"] == "Companion_Talk_Demo")
        talk["channels"][0]["target"]["path"] = "rotation"
        errors = validate(document)
        self.assertTrue(any("Companion_Talk_Demo is missing Mouth_Visemes weight channels" in error for error in errors))

    def test_invalid_animation_sampler_reference_is_reported(self):
        document = valid_character_document()
        wave = next(item for item in document["animations"] if item["name"] == "Companion_Wave")
        wave["channels"][0]["sampler"] = 99
        errors = validate(document)
        self.assertTrue(any("animation Companion_Wave has an invalid sampler reference" in error for error in errors))


if __name__ == "__main__":
    unittest.main()
