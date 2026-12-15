"""Unit tests for smooth, normalized rig skin weights."""
import unittest

from rigging_weights import smooth_segment_weights


class SmoothSegmentWeightsTests(unittest.TestCase):
    def test_nearest_segment_dominates(self):
        weights = smooth_segment_weights(
            (0.0, 0.02, 0.0),
            {
                "upper_arm": ((0.0, 0.0, 0.0), (0.0, 0.0, 1.0)),
                "spine": ((0.8, 0.0, 0.0), (0.8, 0.0, 1.0)),
                "head": ((1.2, 0.0, 0.0), (1.2, 0.0, 1.0)),
            },
        )
        self.assertEqual(weights[0][0], "upper_arm")
        self.assertGreater(weights[0][1], 0.95)

    def test_joint_transition_blends_and_normalizes(self):
        weights = smooth_segment_weights(
            (0.0, 0.0, 0.0),
            {
                "upper_arm": ((-0.1, 0.0, 0.0), (-0.1, 0.0, 1.0)),
                "lower_arm": ((0.1, 0.0, 0.0), (0.1, 0.0, 1.0)),
                "spine": ((0.8, 0.0, 0.0), (0.8, 0.0, 1.0)),
            },
        )
        self.assertEqual({name for name, _weight in weights}, {"upper_arm", "lower_arm"})
        self.assertAlmostEqual(sum(weight for _name, weight in weights), 1.0, places=12)
        self.assertAlmostEqual(weights[0][1], weights[1][1], places=6)

    def test_caps_influences_and_normalizes(self):
        segments = {
            f"bone_{index}": ((index * 0.03, 0.0, 0.0), (index * 0.03, 0.0, 1.0))
            for index in range(12)
        }
        weights = smooth_segment_weights((0.0, 0.0, 0.5), segments, max_influences=4)
        self.assertLessEqual(len(weights), 4)
        self.assertAlmostEqual(sum(weight for _name, weight in weights), 1.0, places=12)
        self.assertTrue(all(weight > 0 for _name, weight in weights))

    def test_degenerate_segment_is_supported(self):
        weights = smooth_segment_weights(
            (0.0, 0.0, 0.0),
            {"root": ((0.0, 0.0, 0.0), (0.0, 0.0, 0.0))},
        )
        self.assertEqual(weights, [("root", 1.0)])

    def test_invalid_configuration_is_rejected(self):
        with self.assertRaises(ValueError):
            smooth_segment_weights((0, 0, 0), {})
        with self.assertRaises(ValueError):
            smooth_segment_weights((0, 0, 0), {"root": ((0, 0, 0), (0, 0, 1))}, falloff=0)


if __name__ == "__main__":
    unittest.main()
