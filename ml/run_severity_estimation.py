"""
Run experimental stenosis severity estimation from vessel diameters.

This script currently accepts manually supplied diameter measurements.
It does not yet automatically extract diameters from YOLO predictions.
"""

import argparse

from severity_estimation import (
    estimate_percent_narrowing,
    estimate_severity
)


def main():

    parser = argparse.ArgumentParser(
        description="Experimental stenosis severity estimation"
    )

    parser.add_argument(
        "--reference-diameter",
        type=float,
        required=True,
        help="Reference vessel diameter"
    )

    parser.add_argument(
        "--stenosis-diameter",
        type=float,
        required=True,
        help="Diameter at stenosis candidate"
    )

    args = parser.parse_args()

    # Calculate percentage narrowing
    narrowing = estimate_percent_narrowing(
        args.reference_diameter,
        args.stenosis_diameter
    )

    # Categorize severity
    result = estimate_severity(narrowing)

    print("\n----- STENOSIS ANALYSIS -----")

    print(
        "Estimated narrowing:",
        result.narrowing_percent,
        "%"
    )

    print(
        "Experimental severity:",
        result.category
    )

    print("Note:", result.note)


if __name__ == "__main__":
    main()