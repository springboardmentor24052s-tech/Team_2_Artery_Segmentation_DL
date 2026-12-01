"""
Experimental stenosis severity categorization.

This module calculates percentage narrowing from supplied vessel diameters
and assigns an experimental category.

IMPORTANT:
This is a research prototype, not a clinically validated diagnostic tool.
"""

from dataclasses import dataclass


@dataclass
class SeverityResult:
    narrowing_percent: float
    category: str
    note: str = "Experimental project estimate; not clinically validated."


def estimate_percent_narrowing(
    reference_diameter: float,
    stenosis_diameter: float
) -> float:
    """
    Calculate percentage narrowing.

    Formula:
        ((Reference diameter - Stenosis diameter)
         / Reference diameter) * 100

    Both diameters must use the same unit, such as pixels.
    """

    reference_diameter = float(reference_diameter)
    stenosis_diameter = float(stenosis_diameter)

    if reference_diameter <= 0:
        raise ValueError("Reference diameter must be greater than zero.")

    if stenosis_diameter < 0:
        raise ValueError("Stenosis diameter cannot be negative.")

    narrowing = (
        (reference_diameter - stenosis_diameter)
        / reference_diameter
    ) * 100

    narrowing = max(0.0, min(100.0, narrowing))

    return round(narrowing, 2)


def estimate_severity(narrowing_percent: float) -> SeverityResult:
    """
    Assign an experimental severity category based on narrowing percentage.
    """

    narrowing_percent = float(narrowing_percent)

    if narrowing_percent < 0:
        raise ValueError("Narrowing percentage cannot be negative.")

    narrowing_percent = min(narrowing_percent, 100.0)

    if narrowing_percent < 25:
        category = "Minimal"

    elif narrowing_percent < 50:
        category = "Mild"

    elif narrowing_percent < 70:
        category = "Moderate"

    elif narrowing_percent < 100:
        category = "Severe"

    else:
        category = "Occluded"

    return SeverityResult(
        narrowing_percent=round(narrowing_percent, 2),
        category=category
    )


if __name__ == "__main__":

    # Example measurements only
    reference_diameter = 10
    stenosis_diameter = 4

    narrowing = estimate_percent_narrowing(
        reference_diameter,
        stenosis_diameter
    )

    result = estimate_severity(narrowing)

    print("Estimated narrowing:", result.narrowing_percent, "%")
    print("Experimental severity:", result.category)
    print(result.note)