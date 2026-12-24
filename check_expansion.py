"""Offline checks for catalogue integrity, model recognition and counts."""
from matcher import components
from hybrid import hybrid_recommend
from quantity import add_quantities
from direct_match import direct_match

assert list(components.id[:100]) == list(range(1,101))
assert components.id.is_unique and components.name.str.casefold().is_unique
assert (components.price_gbp > 0).all()
assert components[["name","category","keywords"]].notna().all().all()
for name in components.name:
    assert direct_match(name).name.tolist() == [name], name
for name in components.name.iloc[50:100]:
    text = "Only two " + name
    parts = add_quantities(text, hybrid_recommend(text))
    assert dict(zip(parts.name, parts.quantity)) == {name: 2}, name
text = "Only two Pico W boards and three ADS1115 modules without a PCF8574"
parts = add_quantities(text, hybrid_recommend(text))
assert dict(zip(parts.name, parts.quantity)) == {"Raspberry Pi Pico W":2, "ADS1115":3}
print(len(components), "components,", components.category.nunique(), "categories. Recognition, exclusions and quantities passed.")

for variant, base in [("Raspberry Pi Pico W","Raspberry Pi Pico"),
                      ("Arduino Nano Every","Arduino Nano"),
                      ("ESP32 S3","ESP32 DevKit")]:
    text = f"Only three {variant} and two {base}"
    results = add_quantities(text, hybrid_recommend(text)).set_index("name")
    assert len(results) == 2 and results.at[base,"quantity"] == 2, results
    assert results.quantity.sum() == 5, results
print("Mixed board variants passed.")
