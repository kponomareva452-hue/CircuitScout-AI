import pandas as pd
from pathlib import Path

BASE_DIR = Path(__file__).parent

components = pd.read_csv(
    BASE_DIR / "data" / "components.csv"
)

projects = pd.read_csv(
    BASE_DIR / "data" / "projects.csv"
)

print("Components:", len(components))
print("Projects:", len(projects))

valid_ids = set(components["id"])

errors = []

for _, row in projects.iterrows():

    ids = str(row["component_ids"]).split(";")

    for component_id in ids:

        if int(component_id) not in valid_ids:

            errors.append(
                f"Project {row['project_id']}: "
                f"Unknown component {component_id}"
            )

if errors:

    for error in errors:
        print(error)

else:
    print("All component references are valid!")