"""Regression tests for the exported facial-expression morph contract."""
import unittest

from validate_companion_glb import (
    REQUIRED_CHARACTER_NODES,
    REQUIRED_CLIPS,
    REQUIRED_EXPRESSIONS,
    REQUIRED_VISEMES,
    validate,
)


def valid_character_document():
    targets = sorted(REQUIRED_VISEMES | REQUIRED_EXPRESSIONS)
    return {
        "asset": {"version": "2.0"},
        "meshes": [{"extras": {"targetNames": targets}}],
        "nodes": [
            {"name": name, "extras": {"targetNames": targets}}
            for name in REQUIRED_CHARACTER_NODES
        ],
        "skins": [{"name": "Companion_Skeleton"}],
        "animations": [{"name": name} for name in REQUIRED_CLIPS],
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


if __name__ == "__main__":
    unittest.main()
