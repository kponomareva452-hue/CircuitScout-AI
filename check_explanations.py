"""Offline checks for match sources, role coverage, and the Streamlit panel."""
from pathlib import Path
from streamlit.testing.v1 import AppTest
from builder_ui import ENGINES
from matcher import projects, components, ai_recommend_components
from hybrid import hybrid_recommend
from explanations import ROLES, CONTEXT, explain


def check(text):
    trace = {"reasons": {}}
    parts = hybrid_recommend(text, trace=trace)
    assert parts.equals(hybrid_recommend(text))
    assert set(trace["reasons"]) == set(parts.name)
    rows = {name:(source,role) for name,source,role in explain(parts, trace)}
    assert all(source and role for source,role in rows.values())
    return trace, rows


if __name__ == "__main__":
    for part in components.itertuples():
        trace, rows = check("Only " + part.name)
        assert rows == {part.name: ("Named in your request", ROLES[part.id])}
        assert "project" not in trace
    for template in projects.itertuples():
        trace = {"reasons": {}}
        parts = ai_recommend_components(template.description, trace=trace)
        assert trace["project"][0] == template.project_id
        assert set(CONTEXT[template.project_id]) <= set(parts.id)
        assert set(trace["reasons"]) == set(parts.name)
        assert all(source == "Similar project" for _,source,_ in explain(parts, trace))
    hand = "Build a robotic hand controlled by a wireless glove with SG90 and without a PCA9685"
    trace, rows = check(hand)
    assert rows["SG90"][0] == "Named in your request + Similar project"
    assert "finger" in rows["SG90"][1]
    assert trace["excluded"] == ["PCA9685"] and "PCA9685" not in rows
    trace, rows = check("bluetooth")
    assert "bluetooth" in rows["ESP32 DevKit"][0] and "project" not in trace
    trace, rows = check("Only two Pico W boards")
    assert list(rows) == ["Raspberry Pi Pico W"] and "project" not in trace
    trace, rows = check("Make a digital thermometer with an LCD1602 I2C instead of the SSD1306 OLED")
    assert rows["LCD1602 I2C"][0] == "Named in your request"
    assert "SSD1306 OLED" not in rows
    assert check("zzzzqqqq")[1] == {}
    print("Catalogue roles, template roles, mixed sources, exclusions and keyword fallback passed.")

    app = AppTest.from_file(str(Path(__file__).with_name("app.py")),default_timeout=45).run()
    app.radio[0].set_value("⚡ Project Builder").run()
    for mode, query, expected in [(0, hand, "Named in your request + Similar project"),
                                  (0, "Two SG90 servos", "Named in your request"),
                                  (1, "Build a robotic hand controlled by a glove", "Similar project"),
                                  (2, "Bluetooth", "Keyword rule · “bluetooth”")]:
        app.text_area[0].set_value(query)
        app.text_input[0].set_value("Paris, France")
        next(x for x in app.selectbox if x.label == "Recommendation engine").set_value(ENGINES[mode])
        next(b for b in app.button if "Analyse my project" in b.label).click().run()
        assert not app.exception, app.exception
        panel = next(x for x in app.expander if x.label == "Why these parts?")
        assert expected in [c.value for c in panel.caption]
        if query == hand:
            assert "PCA9685" not in str([x.value for x in panel.markdown])
            assert any("Excluded components: PCA9685" in i.value for i in app.info)
        if query == "Two SG90 servos":
            assert not any("Cosine similarity" in c.value for c in panel.caption)
    print("All three Streamlit modes passed.")
