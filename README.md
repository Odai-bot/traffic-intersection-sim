# Traffic Intersection Simulator

![tests](https://github.com/Odai-bot/traffic-intersection-sim/actions/workflows/tests.yml/badge.svg)

A small Python project that simulates a 4-way signalized intersection and compares two
traffic-light strategies:

| Controller | How it decides |
|---|---|
| **Fixed-time** | Each direction gets a fixed green (30 s / 30 s), whatever the traffic. |
| **Adaptive** | Watches the queues every second and gives green to the direction with more waiting cars (max-pressure style), with a minimum green for safety and a maximum green so no street is starved. |

The simulator is exposed as a **FastAPI** REST service and covered by a **pytest** suite
that runs on every push with GitHub Actions.

## Result

One simulated hour, default scenario (busier North/South street, seed 42):

```
controller  avg delay (s)  max queue  served  switches
------------------------------------------------------
fixed               12.93          9    1169       109
adaptive             5.29          5    1170       266

Adaptive control cuts average delay by 59.1%
```

With heavier, more unbalanced demand (0.2 veh/s N/S, 0.04 veh/s E/W) the adaptive
controller cuts average delay from 22.3 s to 6.6 s.

## How the model works

- Time advances in 1-second steps.
- Cars arrive on each approach at random (Bernoulli/Poisson) with a configurable rate.
- On green, each approach discharges at the saturation flow (default 0.5 veh/s = one car every 2 s).
- Every phase change costs an all-red clearance interval (default 3 s), so switching too often is penalised.
- Delay = time from arrival until the car leaves the stop line; cars still waiting at the end are counted too.
- The same random seed is used for both controllers, so the comparison is fair and reproducible.

## Project layout

```
intersection_sim/
  controllers.py   fixed-time and adaptive signal controllers
  simulator.py     discrete-time simulation + metrics
  api.py           FastAPI service
  __main__.py      command-line comparison
tests/             27 pytest tests (controllers, simulator invariants, API)
```

## Run it

```bash
python -m venv .venv
# Windows: .venv\Scripts\activate   |   macOS/Linux: source .venv/bin/activate
pip install -r requirements.txt

python -m intersection_sim            # print the comparison table
pytest -q                             # run the tests
uvicorn intersection_sim.api:app --reload   # start the API, docs at http://127.0.0.1:8000/docs
```

### API

| Method | Path | Body | Returns |
|---|---|---|---|
| GET | `/health` | | status and version |
| POST | `/simulate` | scenario + `"controller": "fixed" \| "adaptive"` | metrics for one run |
| POST | `/compare` | scenario | both controllers and `delay_reduction_percent` |

Example:

```bash
curl -X POST http://127.0.0.1:8000/compare -H "Content-Type: application/json" \
  -d '{"duration": 3600, "arrival_rates": {"N": 0.2, "S": 0.2, "E": 0.04, "W": 0.04}}'
```

## Ideas for next steps

- Turning movements and dedicated left-turn phases
- A reinforcement-learning controller trained against the simulator
- Coordinating a corridor of several intersections (green waves)
- A small dashboard that plots queues over time

## Built with AI

This project was built with an AI coding assistant (Claude Code). I defined the problem,
the metrics and the tests, reviewed the code, and used the assistant to speed up
implementation, the same AI-assisted workflow I use for engineering work.
