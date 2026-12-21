"""REST API for the simulator.

Run locally:  uvicorn intersection_sim.api:app --reload
Docs:         http://127.0.0.1:8000/docs
"""

from __future__ import annotations

from typing import Literal

from fastapi import FastAPI, HTTPException
from pydantic import BaseModel, Field

from . import __version__
from .controllers import AdaptiveController, FixedTimeController
from .simulator import SimConfig, Simulator, compare_controllers

app = FastAPI(
    title="Traffic Intersection Simulator",
    version=__version__,
    description="Compare fixed-time and adaptive traffic-signal control on a 4-way intersection.",
)


class Rates(BaseModel):
    N: float = Field(0.12, ge=0, le=1)
    S: float = Field(0.12, ge=0, le=1)
    E: float = Field(0.05, ge=0, le=1)
    W: float = Field(0.05, ge=0, le=1)


class Scenario(BaseModel):
    duration: int = Field(3600, gt=0, le=86_400, description="Simulated seconds")
    arrival_rates: Rates = Rates()
    saturation_flow: float = Field(0.5, gt=0, le=1)
    clearance_time: int = Field(3, ge=0, le=10)
    seed: int = 42

    def to_config(self) -> SimConfig:
        return SimConfig(
            duration=self.duration,
            arrival_rates=self.arrival_rates.model_dump(),
            saturation_flow=self.saturation_flow,
            clearance_time=self.clearance_time,
            seed=self.seed,
        )


class SimulateRequest(Scenario):
    controller: Literal["fixed", "adaptive"] = "adaptive"


@app.get("/health")
def health() -> dict:
    return {"status": "ok", "version": __version__}


@app.post("/simulate")
def simulate(req: SimulateRequest) -> dict:
    try:
        config = req.to_config()
    except ValueError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc
    controller = AdaptiveController() if req.controller == "adaptive" else FixedTimeController()
    return Simulator(config, controller).run().to_dict()


@app.post("/compare")
def compare(scenario: Scenario) -> dict:
    try:
        config = scenario.to_config()
    except ValueError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc
    results = compare_controllers(config)
    fixed, adaptive = results["fixed"], results["adaptive"]
    improvement = (
        round(100 * (fixed.average_delay_s - adaptive.average_delay_s) / fixed.average_delay_s, 1)
        if fixed.average_delay_s
        else 0.0
    )
    return {
        "results": {name: r.to_dict() for name, r in results.items()},
        "delay_reduction_percent": improvement,
    }
