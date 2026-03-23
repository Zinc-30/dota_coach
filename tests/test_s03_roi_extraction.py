"""Tests for S03 anchor localization and ROI slicing."""

import os
import tempfile
import unittest

from src.data_pipeline.roi_locator import ROILocator, S03ErrorCode


class TestS03ROILocator(unittest.TestCase):
    def setUp(self):
        self.locator = ROILocator()

    def test_supported_resolutions_success(self):
        cases = [
            (1920, 1080, "1080p"),
            (2560, 1440, "1440p"),
            (3840, 2160, "4k"),
        ]

        for width, height, expected_profile in cases:
            with self.subTest(width=width, height=height):
                result = self.locator.locate_from_dimensions(width, height)
                payload = result.to_dict()

                self.assertTrue(payload["success"])
                self.assertIn("ability_pool", payload["regions"])
                self.assertIn("picked_area", payload["regions"])
                self.assertGreater(len(payload["slots"]), 0)
                self.assertEqual(payload["diagnostics"]["profile"]["selected"], expected_profile)

                slot_keys = [item["slot_key"] for item in payload["slots"]]
                self.assertTrue(any(key.startswith("ability_pool_") for key in slot_keys))
                self.assertTrue(any(key.startswith("picked_slot_") for key in slot_keys))

    def test_bbox_is_within_zero_one(self):
        result = self.locator.locate_from_dimensions(1920, 1080)
        payload = result.to_dict()

        self.assertTrue(payload["success"])

        for bbox in payload["regions"].values():
            self.assertGreaterEqual(bbox["x"], 0.0)
            self.assertGreaterEqual(bbox["y"], 0.0)
            self.assertGreater(bbox["w"], 0.0)
            self.assertGreater(bbox["h"], 0.0)
            self.assertLessEqual(bbox["x"] + bbox["w"], 1.0)
            self.assertLessEqual(bbox["y"] + bbox["h"], 1.0)

        for slot in payload["slots"]:
            bbox = slot["bbox"]
            self.assertGreaterEqual(bbox["x"], 0.0)
            self.assertGreaterEqual(bbox["y"], 0.0)
            self.assertGreater(bbox["w"], 0.0)
            self.assertGreater(bbox["h"], 0.0)
            self.assertLessEqual(bbox["x"] + bbox["w"], 1.0)
            self.assertLessEqual(bbox["y"] + bbox["h"], 1.0)

    def test_unsupported_aspect_ratio_returns_structured_error(self):
        result = self.locator.locate_from_dimensions(2000, 2000)
        payload = result.to_dict()

        self.assertFalse(payload["success"])
        self.assertEqual(payload["diagnostics"]["error_code"], S03ErrorCode.UNSUPPORTED_ASPECT_RATIO)
        self.assertEqual(payload["diagnostics"]["stage"], "profile_select")
        self.assertIsInstance(payload["diagnostics"]["profile"]["candidate_profiles"], list)

    def test_locate_from_file_with_ppm(self):
        with tempfile.TemporaryDirectory() as tmp_dir:
            ppm_path = os.path.join(tmp_dir, "sample_1080.ppm")
            self._write_minimal_ppm(ppm_path, width=1920, height=1080)

            result = self.locator.locate_from_file(ppm_path)
            payload = result.to_dict()

            self.assertTrue(payload["success"])
            self.assertEqual(payload["diagnostics"]["input_meta"]["width"], 1920)
            self.assertEqual(payload["diagnostics"]["input_meta"]["height"], 1080)
            self.assertEqual(payload["diagnostics"]["input_meta"]["format"], "ppm")

    def test_invalid_file_returns_invalid_image_error(self):
        with tempfile.TemporaryDirectory() as tmp_dir:
            fake_file = os.path.join(tmp_dir, "not_image.txt")
            with open(fake_file, "w", encoding="utf-8") as f:
                f.write("not-an-image")

            result = self.locator.locate_from_file(fake_file)
            payload = result.to_dict()

            self.assertFalse(payload["success"])
            self.assertEqual(payload["diagnostics"]["error_code"], S03ErrorCode.INVALID_IMAGE)
            self.assertEqual(payload["diagnostics"]["stage"], "input_decode")

    @staticmethod
    def _write_minimal_ppm(file_path: str, width: int, height: int):
        # P3 header + one pixel line; parser only reads header tokens.
        content = f"P3\n{width} {height}\n255\n0 0 0\n"
        with open(file_path, "w", encoding="utf-8") as f:
            f.write(content)


if __name__ == "__main__":
    unittest.main()
