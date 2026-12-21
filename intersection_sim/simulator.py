"""Discrete-time (1 s step) simulation of a 4-way signalized intersection."""

from __future__ import annotations

import random
from collections import deque
from dataclasses import asdict, dataclass, field

from .controllers import PHASE_APPROACHES, AdaptiveController, Controller, FixedTimeController

APPROACHES = ("N", "S", "E", "W")


@dataclass
class SimConfig:
    """Simulation parameters.

    arrival_rates: mean vehicles per second arriving on each approach (Poisson process).
    saturation_flow: vehicles per second that can leave one approach on green.
    clearance_time: all-red seconds lost every time the phase changes.
    """

    duration: int = 3600
    arrival_rates: dict[str, float] = field(
        default_factory=lambda: {"N": 0.12, "S": 0.12, "E": 0.05, "W": 0.05}
    )
    saturation_flow: float = 0.5
    clearance_time: int = 3
    seed: int = 42

    def __post_init__(self) -> None:
        if self.duration <= 0:
            raise ValueError("duration must be positive")
        if set(self.arrival_rates) != set(APPROACHES):
            raise ValueError(f"arrival_rates must have exactly the keys {APPROACHES}")
        if any(r < 0 or r > 1 for r in self.arrival_rates.values()):
            raise ValueError("arrival rates must be between 0 and 1 vehicles/second")
        if not 0 < self.saturation_flow <= 1:
            raise ValueError("saturation_flow must be in (0, 1]")
        if self.clearance_time < 0:
            raise ValueError("clearance_time must be >= 0")


@dataclass
class SimResult:
    controller: str
    vehicles_arrived: int
    vehicles_served: int
    average_delay_s: float
    max_queue: int
    final_queue: int
    phase_switches: int
    throughput_per_hour: float

    def to_dict(self) -> dict:
        return asdict(self)


class Simulator:
    """Runs one controller against one traffic scenario."""

    def __init__(self, config: SimConfig, controller: Controller) -> None:
        self.config = config
        self.controller = controller

    def run(self) -> SimResult:
        cfg = self.config
        rng = random.Random(cfg.seed)
        queues: dict[str, deque[int]] = {a: deque() for a in APPROACHES}
        # fractional discharge capacity carried between steps, per approach
        credit = {a: 0.0 for a in APPROACHES}

        phase, time_in_phase, clearance_left = 0, 0, 0
        arrived = served = switches = max_queue = 0
        total_delay = 0

        for t in range(cfg.duration):
            # 1. arrivals (Bernoulli per second approximates Poisson for small rates)
            for a in APPROACHES:
                if rng.random() < cfg.arrival_rates[a]:
                    queues[a].append(t)
                    arrived += 1

            # 2. signal decision
            if clearance_left > 0:
                clearance_left -= 1
            else:
                lengths = {a: len(q) for a, q in queues.items()}
                new_phase = self.controller.next_phase(phase, time_in_phase, lengths)
                if new_phase != phase:
                    phase, time_in_phase = new_phase, 0
                    switches += 1
                    clearance_left = cfg.clearance_time
                    for a in APPROACHES:
                        credit[a] = 0.0

            # 3. discharge on green
            if clearance_left == 0:
                for a in PHASE_APPROACHES[phase]:
                    credit[a] += cfg.saturation_flow
                    while credit[a] >= 1 and queues[a]:
                        credit[a] -= 1
                        total_delay += t - queues[a].popleft()
                        served += 1
                    if not queues[a]:
                        credit[a] = min(credit[a], 1.0)
                time_in_phase += 1

            max_queue = max(max_queue, max(len(q) for q in queues.values()))

        # vehicles still waiting count their delay so far (penalises starvation)
        for q in queues.values():
            total_delay += sum(cfg.duration - arr for arr in q)

        return SimResult(
            controller=self.controller.name,
            vehicles_arrived=arrived,
            vehicles_served=served,
            average_delay_s=round(total_delay / arrived, 2) if arrived else 0.0,
            max_queue=max_queue,
            final_queue=sum(len(q) for q in queues.values()),
            phase_switches=switches,
            throughput_per_hour=round(served * 3600 / cfg.duration, 1),
        )


def compare_controllers(config: SimConfig) -> dict[str, SimResult]:
    """Run the same scenario (same random seed) under both controllers."""
    return {
        c.name: Simulator(config, c).run()
        for c in (FixedTimeController(), AdaptiveController())
    }
