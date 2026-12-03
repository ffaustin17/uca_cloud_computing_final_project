"""Bounded, disclosed service-time model for demonstrating document concurrency."""

import math
from dataclasses import dataclass


@dataclass(frozen=True)
class RowWorkModel:
    base_seconds: float = 1.0
    seconds_per_row: float = 0.02
    maximum_seconds: float = 18.0

    def __post_init__(self):
        values = (self.base_seconds, self.seconds_per_row, self.maximum_seconds)
        if not all(math.isfinite(value) for value in values):
            raise ValueError("Row workload settings must be finite")
        if not 0 <= self.base_seconds <= self.maximum_seconds <= 30:
            raise ValueError("Require 0 <= base <= maximum <= 30 seconds")
        if self.maximum_seconds == 0 or not 0 <= self.seconds_per_row <= 1:
            raise ValueError("Require a positive maximum and 0 <= seconds per row <= 1")

    def duration(self, rows: int) -> float:
        if rows < 0:
            raise ValueError("Row count cannot be negative")
        return min(self.maximum_seconds, self.base_seconds + rows * self.seconds_per_row)
