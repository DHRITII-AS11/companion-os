from __future__ import annotations

import importlib.util
import json
import unittest
from pathlib import Path

HERE = Path(__file__).resolve().parent
SPEC = importlib.util.spec_from_file_location("validate_character_profile", HERE / "validate_character_profile.py")
MODULE = importlib.util.module_from_spec(SPEC)
assert SPEC and SPEC.loader
SPEC.loader.exec_module(MODULE)


class CharacterProfileValidationTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.profile = json.loads((HERE / "character_profile.json").read_text(encoding="utf-8"))

    def test_repository_profile_is_valid_and_unlocked(self):
        self.assertEqual(MODULE.validate(self.profile), [])
        self.assertIs(self.profile["identity_locked"], False)

    def test_rejects_invalid_palette_color(self):
        profile = {**self.profile, "palette": ["#FFFFFF", "blue"]}
        self.assertTrue(any("palette" in error for error in MODULE.validate(profile)))

    def test_rejects_out_of_range_proportions(self):
        profile = {**self.profile, "proportions": {"shoulder_width": 0.9, "waist_width": 0.29}}
        self.assertTrue(any("shoulder_width" in error for error in MODULE.validate(profile)))

    def test_rejects_identity_lock_before_approval(self):
        profile = {**self.profile, "identity_locked": True}
        self.assertTrue(any("identity_locked" in error for error in MODULE.validate(profile)))


if __name__ == "__main__":
    unittest.main()
