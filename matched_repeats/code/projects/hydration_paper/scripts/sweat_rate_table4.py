"""Exact ACSM Table 4 lookup with a clearly labelled exploratory interpolation."""

from __future__ import annotations

import csv
from itertools import product
from pathlib import Path


DATA_PATH = Path(__file__).resolve().parents[1] / "data" / "acsm_table4_sweat_rates.csv"


def _load_grid() -> dict[tuple[float, float, float], float]:
    with DATA_PATH.open(newline="", encoding="utf-8") as handle:
        rows = csv.DictReader(handle)
        return {
            (
                float(row["body_mass_kg"]),
                float(row["ambient_temperature_c"]),
                float(row["running_speed_kmh"]),
            ): float(row["predicted_sweat_rate_l_h"])
            for row in rows
        }


GRID = _load_grid()
BODY_MASSES = sorted({key[0] for key in GRID})
TEMPERATURES = sorted({key[1] for key in GRID})
SPEEDS = sorted({key[2] for key in GRID})


def _bounds(value: float, axis: list[float]) -> tuple[float, float] | None:
    if value < axis[0] or value > axis[-1]:
        return None
    lower = max(point for point in axis if point <= value)
    upper = min(point for point in axis if point >= value)
    return lower, upper


def _axis_weights(value: float, lower: float, upper: float) -> list[tuple[float, float]]:
    if lower == upper:
        return [(lower, 1.0)]
    fraction = (value - lower) / (upper - lower)
    return [(lower, 1.0 - fraction), (upper, fraction)]


def estimate_table4_sweat_rate(
    body_mass_kg: float,
    ambient_temperature_c: float,
    running_speed_kmh: float,
) -> dict:
    """Return an exact grid value or an author-defined exploratory interpolation."""
    values = (float(body_mass_kg), float(ambient_temperature_c), float(running_speed_kmh))
    axes = (BODY_MASSES, TEMPERATURES, SPEEDS)
    bounds = [_bounds(value, axis) for value, axis in zip(values, axes)]
    domain = {
        "body_mass_kg": [BODY_MASSES[0], BODY_MASSES[-1]],
        "ambient_temperature_c": [TEMPERATURES[0], TEMPERATURES[-1]],
        "running_speed_kmh": [SPEEDS[0], SPEEDS[-1]],
    }
    if any(bound is None for bound in bounds):
        return {
            "available": False,
            "status": "outside_source_domain",
            "domain": domain,
            "source": "Sawka et al. 2007, Table 4",
        }

    if values in GRID:
        estimate = GRID[values]
        status = "literature_table_value"
    else:
        weighted_axes = [
            _axis_weights(value, bound[0], bound[1])
            for value, bound in zip(values, bounds)
        ]
        estimate = 0.0
        for mass_item, temp_item, speed_item in product(*weighted_axes):
            point = (mass_item[0], temp_item[0], speed_item[0])
            estimate += GRID[point] * mass_item[1] * temp_item[1] * speed_item[1]
        status = "author_defined_exploratory_interpolation"

    return {
        "available": True,
        "sweat_rate_l_h": round(estimate, 3),
        "status": status,
        "domain": domain,
        "source": (
            "Sawka et al. 2007, Table 4"
            if status == "literature_table_value"
            else "Author-defined trilinear interpolation between Sawka et al. 2007 Table 4 grid values"
        ),
        "uncertainty": (
            "individual variance was not reported in the source table; interpolation was not proposed or validated by ACSM"
            if status != "literature_table_value"
            else "individual variance was not reported in the source table"
        ),
    }
