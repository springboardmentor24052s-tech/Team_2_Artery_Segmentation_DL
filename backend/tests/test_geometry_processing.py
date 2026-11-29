import unittest

import cv2
import numpy as np

from app.services.centerline import extract_centerline
from app.services.postprocessing import postprocess_mask
from app.services.stenosis_measurement import evaluate_pixel_narrowing


class GeometryProcessingTests(unittest.TestCase):
    def test_empty_masks_produce_empty_geometry_results(self):
        mask = np.zeros((32, 32), dtype=np.uint8)

        processed = postprocess_mask(mask)
        centerline = extract_centerline(processed["mask"])
        report = evaluate_pixel_narrowing(
            processed["mask"],
            centerline_result=centerline,
        )

        self.assertEqual(processed["component_count"], 0)
        self.assertEqual(processed["cleaned_foreground_pixels"], 0)
        self.assertEqual(centerline["centerline_pixel_count"], 0)
        self.assertEqual(report["diameters"]["branch_count"], 0)
        self.assertEqual(report["report"]["results"], [])

    def test_three_channel_masks_are_normalized_to_grayscale(self):
        mask = np.zeros((32, 32), dtype=np.uint8)
        mask[8:24, 10:22] = 255
        color_mask = cv2.cvtColor(mask, cv2.COLOR_GRAY2BGR)

        processed = postprocess_mask(color_mask)
        centerline = extract_centerline(color_mask)

        self.assertEqual(processed["component_count"], 1)
        self.assertGreater(centerline["centerline_pixel_count"], 0)

    def test_invalid_mask_dimensions_are_rejected(self):
        invalid_mask = np.zeros((8, 8, 2), dtype=np.uint8)

        with self.assertRaisesRegex(ValueError, "one or three channels"):
            postprocess_mask(invalid_mask)
        with self.assertRaisesRegex(ValueError, "one or three channels"):
            extract_centerline(invalid_mask)


if __name__ == "__main__":
    unittest.main()
