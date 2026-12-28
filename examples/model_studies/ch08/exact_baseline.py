"""Offline exact baseline for the 30 four-person assignments in Table 8.2.

Run from the repository root. The JSON report goes to stdout. Inputs and
reference solutions stay untouched. No model, network or API key is needed.
"""
import itertools
import json
import platform
from pathlib import Path
from statistics import median
from time import perf_counter_ns

STUDY = Path(__file__).resolve().parents[1] / "studies/deepseek_2026-12-02"
BATCHES = 101
REPETITIONS = 50


def solve(people, allowed_positions):
    """Return the first solution in input order, scanning every permutation."""
    first = None
    for order in itertools.permutations(people):
        if all(i in allowed_positions[person] for i, person in enumerate(order)):
            if first is None:
                first = list(order)
    return first


def measure(people, allowed_positions):
    # Warm up this input before recording wall time. Exclude scoring and I/O.
    result = solve(people, allowed_positions)
    elapsed = []
    for _ in range(BATCHES):
        start = perf_counter_ns()
        for _ in range(REPETITIONS):
            solve(people, allowed_positions)
        elapsed.append((perf_counter_ns() - start) / REPETITIONS)
    return result, median(elapsed)


def main():
    tasks = json.loads((STUDY / "tasks.json").read_text(encoding="utf-8"))
    results = []
    for task in tasks:
        if task["chapter"] != 8:
            continue
        answer, duration = measure(task["people"], task["allowed_positions"])
        # Reference data are used only after the solve and timing steps.
        valid = task["valid_assignments"]
        correct = answer in valid if valid else answer is None
        results.append({"id": task["id"], "assignment": answer, "correct": correct,
                        "median_ns": duration})

    report = {
        "input": "studies/deepseek_2026-12-02/tasks.json",
        "environment": {
            "python": platform.python_implementation() + " " + platform.python_version(),
            "os": platform.system(),
            "architecture": platform.machine(),
        },
        "timer": "perf_counter_ns",
        "batches_per_task": BATCHES,
        "solves_per_batch": REPETITIONS,
        "correct": sum(row["correct"] for row in results),
        "median_of_task_medians_ns": median(row["median_ns"] for row in results),
        "tasks": results,
    }
    print(json.dumps(report, indent=2))
    if len(results) != 30 or report["correct"] != 30:
        raise SystemExit("The 30 reference tasks did not all pass.")


if __name__ == "__main__":
    main()
