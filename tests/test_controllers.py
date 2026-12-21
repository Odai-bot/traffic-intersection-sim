import pytest

from intersection_sim import AdaptiveController, FixedTimeController


def q(n=0, s=0, e=0, w=0):
    return {"N": n, "S": s, "E": e, "W": w}


def test_fixed_switches_only_after_green_time():
    c = FixedTimeController(green_ns=20, green_ew=10)
    assert c.next_phase(0, 19, q(e=50)) == 0
    assert c.next_phase(0, 20, q()) == 1
    assert c.next_phase(1, 10, q()) == 0


def test_adaptive_respects_min_green():
    c = AdaptiveController(min_green=8)
    assert c.next_phase(0, 3, q(e=30, w=30)) == 0


def test_adaptive_switches_when_cross_street_has_more_pressure():
    c = AdaptiveController(min_green=5, switch_margin=3)
    assert c.next_phase(0, 6, q(n=1, s=1, e=4, w=2)) == 1


def test_adaptive_holds_when_green_is_busier():
    c = AdaptiveController(min_green=5)
    assert c.next_phase(0, 6, q(n=10, s=8, e=2)) == 0


def test_adaptive_skips_empty_green():
    c = AdaptiveController(min_green=5)
    assert c.next_phase(1, 6, q(n=1)) == 0


def test_adaptive_max_green_prevents_starvation():
    c = AdaptiveController(min_green=5, max_green=30)
    assert c.next_phase(0, 30, q(n=40, s=40, e=1)) == 1


def test_bad_parameters():
    with pytest.raises(ValueError):
        AdaptiveController(min_green=10, max_green=5)
    with pytest.raises(ValueError):
        AdaptiveController(min_green=0)
