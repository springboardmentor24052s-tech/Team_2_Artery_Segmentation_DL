"""
Estimate local vessel diameter from a binary vessel mask.

Uses OpenCV distance transform at supplied centerline points.

Input:
    Binary vessel mask: 2D image where vessel pixels are nonzero
    Centerline points: list of (x, y) coordinates

Output:
    Estimated vessel diameter in pixels

IMPORTANT:
The quality of this measurement depends on the vessel mask and centerline.
"""

import numpy as np
import cv2


def measure_diameters(
    binary_vessel_mask: np.ndarray,
    centerline_points: list
) -> list:
    """
    Estimate diameter at each supplied centerline point.

    Diameter is approximated as:
        2 * distance from centerline point to vessel boundary
    """

    if binary_vessel_mask is None:
        raise ValueError("Vessel mask is missing.")

    if binary_vessel_mask.ndim != 2:
        raise ValueError("Vessel mask must be a 2D image.")

    # Convert mask to binary format
    mask = (binary_vessel_mask > 0).astype(np.uint8)

    if not np.any(mask):
        return []

    # Calculate distance from vessel pixels to nearest background pixel
    distance_map = cv2.distanceTransform(
        mask,
        cv2.DIST_L2,
        5
    )

    height, width = mask.shape

    measurements = []

    for point in centerline_points:

        x, y = point

        x = int(x)
        y = int(y)

        # Check whether point is inside image
        if not (0 <= x < width and 0 <= y < height):
            continue

        radius = float(distance_map[y, x])

        diameter = 2 * radius

        measurements.append({
            "x": x,
            "y": y,
            "radius_px": round(radius, 3),
            "diameter_px": round(diameter, 3)
        })

    return measurements


if __name__ == "__main__":

    # Create a synthetic vessel mask for testing
    mask = np.zeros((100, 100), dtype=np.uint8)

    mask[40:60, 10:90] = 255

    centerline_points = [
        (25, 50),
        (50, 50),
        (75, 50)
    ]

    results = measure_diameters(
        mask,
        centerline_points
    )

    print("Diameter measurements:")

    for result in results:
        print(result)