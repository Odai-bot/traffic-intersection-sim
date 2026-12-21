"""Signal controllers.

The intersection has two phases:
  * phase 0 -> North/South approaches have green
  * phase 1 -> East/West approaches have green

A controller is asked once per simulation step (1 second) which phase should be
green, given the current queue lengths. Switching phase costs a fixed
"all-red" clearance time, during which no approach discharges.
"""

from __future__ import annotations

from abc import ABC, abstractmethod
from typing import Mapping

PHASE_APPROACHES: dict[int, tuple[str, str]] = {0: ("N", "S"), 1: ("E", "W")}


class Controller(ABC):
    """Base class: decides the next phase from the observed queues."""

    name: str = "base"

    def __init__(self, min_green: int = 5) -> None:
        if min_green < 1:
            raise ValueError("min_green must be >= 1")
        self.min_green = min_green

    @abstractmethod
    def next_phase(self, phase: int, time_in_phase: int, queues: Mapping[str, int]) -> int:
        """Return the phase (0 or 1) that should be green next."""


class FixedTimeController(Controller):
    """Classic pre-timed signal: each phase gets a fixed green, regardless of demand."""

    name = "fixed"

    def __init__(self, green_ns: int = 30, green_ew: int = 30) -> None:
        super().__init__(min_green=min(green_ns, green_ew))
        self.green = {0: green_ns, 1: green_ew}

    def next_phase(self, phase: int, time_in_phase: int, queues: Mapping[str, int]) -> int:
        return 1 - phase if time_in_phase >= self.green[phase] else phase


class AdaptiveController(Controller):
    """Demand-responsive controller (a simple max-pressure style policy).

    After ``min_green`` seconds it switches when the waiting queue on the red
    phase exceeds the queue on the green phase by ``switch_margin`` vehicles,
    or when the green phase is empty while the other phase has demand. A
    ``max_green`` cap prevents starving the cross street.
    """

    name = "adaptive"

    def __init__(self, min_green: int = 8, max_green: int = 60, switch_margin: int = 3) -> None:
        super().__init__(min_green=min_green)
        if max_green < min_green:
            raise ValueError("max_green must be >= min_green")
        self.max_green = max_green
        self.switch_margin = switch_margin

    @staticmethod
    def _pressure(phase: int, queues: Mapping[str, int]) -> int:
        return sum(queues[a] for a in PHASE_APPROACHES[phase])

    def next_phase(self, phase: int, time_in_phase: int, queues: Mapping[str, int]) -> int:
        if time_in_phase < self.min_green:
            return phase
        other = 1 - phase
        green_q = self._pressure(phase, queues)
        red_q = self._pressure(other, queues)
        if time_in_phase >= self.max_green and red_q > 0:
            return other
        if green_q == 0 and red_q > 0:
            return other
        if red_q - green_q >= self.switch_margin:
            return other
        return phase
