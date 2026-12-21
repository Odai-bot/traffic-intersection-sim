from fastapi.testclient import TestClient

from intersection_sim.api import app

client = TestClient(app)


def test_health():
    r = client.get("/health")
    assert r.status_code == 200
    assert r.json()["status"] == "ok"


def test_simulate_default_is_adaptive():
    r = client.post("/simulate", json={"duration": 600})
    assert r.status_code == 200
    body = r.json()
    assert body["controller"] == "adaptive"
    assert body["vehicles_served"] + body["final_queue"] == body["vehicles_arrived"]


def test_simulate_fixed():
    r = client.post("/simulate", json={"duration": 600, "controller": "fixed"})
    assert r.status_code == 200
    assert r.json()["controller"] == "fixed"


def test_compare_reports_improvement():
    r = client.post(
        "/compare",
        json={"duration": 3600, "arrival_rates": {"N": 0.2, "S": 0.2, "E": 0.04, "W": 0.04}},
    )
    assert r.status_code == 200
    body = r.json()
    assert set(body["results"]) == {"fixed", "adaptive"}
    assert body["delay_reduction_percent"] > 0


def test_validation_errors():
    assert client.post("/simulate", json={"duration": -5}).status_code == 422
    assert client.post("/simulate", json={"controller": "magic"}).status_code == 422
    bad_rate = {"arrival_rates": {"N": 3, "S": 0, "E": 0, "W": 0}}
    assert client.post("/compare", json=bad_rate).status_code == 422
