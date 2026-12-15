"""Dependency-free smooth skin-weight calculations for the Blender generator."""
from __future__ import annotations

import math
from typing import Mapping, Sequence


def _distance_to_segment(
    point: Sequence[float],
    start: Sequence[float],
    end: Sequence[float],
) -> float:
    if len(point) != 3 or len(start) != 3 or len(end) != 3:
        raise ValueError("points and segment endpoints must be 3D")
    direction = tuple(float(end[i]) - float(start[i]) for i in range(3))
    offset = tuple(float(point[i]) - float(start[i]) for i in range(3))
    length_squared = sum(value * value for value in direction)
    if length_squared <= 1e-12:
        return math.sqrt(sum(value * value for value in offset))
    projection = sum(offset[i] * direction[i] for i in range(3)) / length_squared
    projection = max(0.0, min(1.0, projection))
    closest = tuple(float(start[i]) + projection * direction[i] for i in range(3))
    return math.sqrt(sum((float(point[i]) - closest[i]) ** 2 for i in range(3)))


def smooth_segment_weights(
    point: Sequence[float],
    segments: Mapping[str, tuple[Sequence[float], Sequence[float]]],
    *,
    max_influences: int = 4,
    falloff: float = 0.18,
) -> list[tuple[str, float]]:
    """Return sorted, normalized bone influences based on distance to bone segments.

    A Gaussian falloff relative to the closest segment gives smooth transitions
    around joints without assigning negligible weights to distant bones.
    """
    if not segments:
        raise ValueError("at least one deform segment is required")
    if max_influences < 1:
        raise ValueError("max_influences must be positive")
    if not math.isfinite(falloff) or falloff <= 0:
        raise ValueError("falloff must be a finite positive number")

    distances = sorted(
        (
            _distance_to_segment(point, start, end),
            name,
        )
        for name, (start, end) in segments.items()
    )
    closest = distances[0][0]
    candidates = distances[:max_influences]
    raw = [
        (name, math.exp(-0.5 * ((distance - closest) / falloff) ** 2))
        for distance, name in candidates
    ]
    # Discard numerically irrelevant influences while always retaining the closest.
    raw = [item for index, item in enumerate(raw) if index == 0 or item[1] >= 0.015]
    total = sum(weight for _name, weight in raw)
    if not math.isfinite(total) or total <= 0:
        return [(distances[0][1], 1.0)]
    normalized = [(name, weight / total) for name, weight in raw]
    # Correct floating-point accumulation so every vertex sums exactly to one.
    name, weight = normalized[0]
    normalized[0] = (name, weight + (1.0 - sum(value for _key, value in normalized)))
    return normalized
