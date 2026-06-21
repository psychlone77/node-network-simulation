from __future__ import annotations
import math
from dataclasses import dataclass


@dataclass(frozen=True)
class Position:
    x: float
    y: float

    def get_distance_to(self, other: Position) -> float:
        delta_x = self.x - other.x
        delta_y = self.y - other.y
        return math.sqrt(delta_x**2 + delta_y**2)
