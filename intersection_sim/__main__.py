"""Command line: python -m intersection_sim [--duration 3600] [--seed 42]"""

import argparse

from .simulator import SimConfig, compare_controllers


def main() -> None:
    parser = argparse.ArgumentParser(description="Compare fixed vs adaptive signal control.")
    parser.add_argument("--duration", type=int, default=3600)
    parser.add_argument("--seed", type=int, default=42)
    args = parser.parse_args()

    results = compare_controllers(SimConfig(duration=args.duration, seed=args.seed))
    header = f"{'controller':<10}{'avg delay (s)':>15}{'max queue':>11}{'served':>8}{'switches':>10}"
    print(header)
    print("-" * len(header))
    for r in results.values():
        print(
            f"{r.controller:<10}{r.average_delay_s:>15}{r.max_queue:>11}"
            f"{r.vehicles_served:>8}{r.phase_switches:>10}"
        )
    f, a = results["fixed"].average_delay_s, results["adaptive"].average_delay_s
    if f:
        print(f"\nAdaptive control cuts average delay by {100 * (f - a) / f:.1f}%")


if __name__ == "__main__":
    main()
