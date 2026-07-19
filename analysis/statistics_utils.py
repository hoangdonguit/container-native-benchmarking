from __future__ import annotations

import statistics
from collections.abc import Iterable


def percentile(sorted_values: list[int], percent: float) -> float:
    """Calculate a percentile using linear interpolation."""
    if not sorted_values:
        raise ValueError("percentile requires at least one value")

    if not 0 <= percent <= 100:
        raise ValueError("percent must be between 0 and 100")

    if len(sorted_values) == 1:
        return float(sorted_values[0])

    position = (len(sorted_values) - 1) * (percent / 100.0)
    lower = int(position)
    upper = min(lower + 1, len(sorted_values) - 1)
    fraction = position - lower

    return (
        sorted_values[lower]
        + (sorted_values[upper] - sorted_values[lower]) * fraction
    )


def describe(values: Iterable[float]) -> dict[str, float]:
    """Return descriptive statistics across repeated runs."""
    materialized = [float(value) for value in values]

    if not materialized:
        raise ValueError("describe requires at least one value")

    return {
        "mean": statistics.fmean(materialized),
        "median": statistics.median(materialized),
        "stdev": (
            statistics.stdev(materialized)
            if len(materialized) >= 2
            else 0.0
        ),
        "min": min(materialized),
        "max": max(materialized),
    }


def round_float(value: float, digits: int = 6) -> float:
    return round(float(value), digits)
