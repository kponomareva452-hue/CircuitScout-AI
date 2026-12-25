"""Evaluate the current checkout using the Project Builder hybrid call path."""
import csv
import json
from pathlib import Path
from statistics import mean

from hybrid import hybrid_recommend
from matcher import components
from quantity import add_quantities

ROOT = Path(__file__).resolve().parent


def score(case):
    trace = {"reasons": {}}
    parts = hybrid_recommend(case["query"], trace=trace)
    counts = {}
    if not parts.empty:
        rows = add_quantities(trace["request"], parts)
        counts = dict(zip(rows.name, map(int, rows.quantity)))
    actual, expected = set(counts), set(case["expected"])
    overlap = len(actual & expected)
    quantities = case["quantities"]
    excluded = set(case["excluded"])
    return dict(
        id=case["id"], category=case["category"],
        precision=overlap / len(actual) if actual else float(not expected),
        recall=overlap / len(expected) if expected else float(not actual),
        f1=2 * overlap / (len(actual) + len(expected)) if actual or expected else 1.0,
        exact=int(actual == expected),
        qty_correct=sum(counts.get(k) == v for k, v in quantities.items()),
        qty_total=len(quantities), excl_correct=len(excluded - actual),
        excl_total=len(excluded), missing="; ".join(sorted(expected - actual)),
        extra="; ".join(sorted(actual - expected)), predicted=json.dumps(counts),
    )


def main():
    cases = json.loads((ROOT / "benchmark_final.json").read_text(encoding="utf-8"))
    names = set(components.name)
    for case in cases:
        unknown = set(case["expected"] + case["excluded"]) - names
        if unknown:
            raise ValueError(f"Unknown components in {case['id']}: {unknown}")
    rows = [score(case) for case in cases]
    with (ROOT / "benchmark_current_results.csv").open("w", newline="", encoding="utf-8") as file:
        writer = csv.DictWriter(file, fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)
    for category in ["ALL", *sorted({r["category"] for r in rows})]:
        group = [r for r in rows if category == "ALL" or r["category"] == category]
        scores = [f"{k}={mean(r[k] for r in group):.1%}"
                  for k in ("precision", "recall", "f1", "exact")]
        for key in ("qty", "excl"):
            total = sum(r[key + "_total"] for r in group)
            correct = sum(r[key + "_correct"] for r in group)
            if total:
                scores.append(f"{key}={correct}/{total}")
        print(category, f"n={len(group)}", *scores)


if __name__ == "__main__":
    main()
