"""Read the project rules on each check so CSV edits apply on the next run."""
import csv
from pathlib import Path

RULES_PATH = Path(__file__).parent / "data" / "compatibility_rules.csv"


def check_compatibility(parts):
    """Check required quantities, including parts the user already owns."""
    active = parts.loc[parts["quantity"] > 0]
    counts = active.groupby("name")["quantity"].sum().to_dict()
    warnings = []

    with RULES_PATH.open(encoding="utf-8-sig", newline="") as file:
        for rule in csv.DictReader(file):
            names = {name.strip() for name in rule["components"].split("|")}

            if rule["kind"] == "all":
                # Every listed component must be present.
                matches = names.issubset(counts)
            elif rule["kind"] == "total":
                # Two of the same model count as two devices.
                total = sum(counts.get(name, 0) for name in names)
                minimum = int(rule["min_total"])
                maximum = int(rule["max_total"]) if rule["max_total"] else None
                matches = total >= minimum and (maximum is None or total <= maximum)
            else:
                raise ValueError(f"Unknown compatibility rule: {rule['kind']}")

            if matches:
                warnings.append(rule["message"])

    return warnings
