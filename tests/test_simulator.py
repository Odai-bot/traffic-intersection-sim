import pytest

from intersection_sim import (
    AdaptiveController,
    FixedTimeController,
    SimConfig,
    Simulator,
    compare_controllers,
)

ZERO = {"N": 0.0, "S": 0.0, "E": 0.0, "W": 0.0}


def test_same_seed_is_deterministic():
    cfg = SimConfig(duration=600, seed=7)
    a = Simulator(cfg, AdaptiveController()).run()
    b = Simulator(cfg, AdaptiveController()).run()
    assert a == b


def test_no_traffic_means_no_delay():
    r = Simulator(SimConfig(duration=300, arrival_rates=ZERO), FixedTimeController()).run()
    assert r.vehicles_arrived == 0
    assert r.average_delay_s == 0.0
    assert r.max_queue == 0


def test_vehicles_are_conserved():
    r = Simulator(SimConfig(duration=1800), FixedTimeController()).run()
    assert r.vehicles_served + r.final_queue == r.vehicles_arrived


def test_served_never_exceeds_capacity():
    cfg = SimConfig(duration=600, arrival_rates={a: 1.0 for a in "NSEW"}, saturation_flow=0.5)
    r = Simulator(cfg, FixedTimeController()).run()
    # at most two approaches discharge at saturation_flow each second
    assert r.vehicles_served <= 2 * 0.5 * cfg.duration


def test_adaptive_beats_fixed_on_unbalanced_demand():
    cfg = SimConfig(duration=3600, arrival_rates={"N": 0.2, "S": 0.2, "E": 0.04, "W": 0.04})
    results = compare_controllers(cfg)
    assert results["adaptive"].average_delay_s < results["fixed"].average_delay_s


@pytest.mark.parametrize("seed", range(5))
def test_adaptive_not_worse_across_seeds(seed):
    results = compare_controllers(SimConfig(duration=1800, seed=seed))
    assert results["adaptive"].average_delay_s <= results["fixed"].average_delay_s


@pytest.mark.parametrize(
    "kwargs",
    [
        {"duration": 0},
        {"arrival_rates": {"N": 0.1}},
        {"arrival_rates": {"N": 1.5, "S": 0, "E": 0, "W": 0}},
        {"saturation_flow": 0},
        {"clearance_time": -1},
    ],
)
def test_invalid_config_rejected(kwargs):
    with pytest.raises(ValueError):
        SimConfig(**kwargs)
