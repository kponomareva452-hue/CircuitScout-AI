"""Offline regression for 25 more starter projects. Run from the app folder."""
from matcher import projects, components, find_projects, ai_recommend_components
from hybrid import hybrid_recommend

examples = {
    26: "What colour is this object? Show its RGB values",
    27: "Control my desk lamp with a swipe gesture",
    28: "I need a lux meter for ambient light",
    29: "Show my magnetic heading on a compass",
    30: "Count my steps while walking with a pedometer",
    31: "Monitor vibration on my workbench",
    32: "Read a shaft angle using a magnet",
    33: "Parking proximity alert with beeping",
    34: "Show the identifier from an RFID card",
    35: "Display my GPS coordinates and speed",
    36: "I want a scrolling dot matrix sign",
    37: "A bedside clock that works offline",
    38: "Make a kitchen countdown timer",
    39: "A macro pad for keyboard shortcuts over USB",
    40: "Make my own USB gamepad with a thumbstick",
    41: "A binary half adder that shows sum and carry",
    42: "An indicator flashing at an adjustable rate with a timer chip",
    43: "Make an LED chaser with a shift register",
    44: "More inputs for a button panel with a GPIO expander",
    45: "Log multichannel analog signals with an ADC",
    46: "Measure power consumption and current",
    47: "Track humidity in my greenhouse",
    48: "Monitor indoor air quality and gas resistance",
    49: "A little two wheel rover with geared motors",
    50: "Robot pet with animated eyes that reacts to shaking",
}

if __name__ == "__main__":
    assert projects.project_id.is_unique and projects.description.str.casefold().is_unique
    assert set(range(1,51)) <= set(projects.project_id)
    targets = {}
    for row in projects.itertuples():
        ids = list(map(int, row.component_ids.split(";")))
        assert len(ids)==len(set(ids)) and set(ids)<=set(components.id), row
        targets[row.project_id] = set(ids)
    failures = []
    for pid, prompt in examples.items():
        assert prompt.casefold() not in set(projects.description.str.casefold())
        matches = find_projects(prompt)
        best = None if matches.empty else int(matches.iloc[0].project_id)
        if (best != pid or set(ai_recommend_components(prompt).id) != targets[pid]
                or set(hybrid_recommend(prompt).id) != targets[pid]):
            failures.append((pid, best, prompt))
    print(f"{len(projects)} valid projects. {len(examples)-len(failures)}/{len(examples)} extra example prompts passed.")
    assert not failures, failures

    from quantity import add_quantities
    for pid, extra, expected in [
        (49, "", {"N20 Gearmotor": 2}),
        (49, " with four motors", {"N20 Gearmotor": 4}),
        (41, "", {"Red LED": 2, "Push Button": 2}),
        (43, "", {"Red LED": 8}),
        (43, " with six LEDs", {"Red LED": 6}),
        (40, " with four action buttons", {"Push Button": 4}),
    ]:
        text = examples[pid] + extra
        result = add_quantities(text, hybrid_recommend(text)).set_index("name")
        for part, count in expected.items():
            assert result.at[part, "quantity"] == count, (text, part, result)
    print("Six default and explicit quantity checks passed.")
