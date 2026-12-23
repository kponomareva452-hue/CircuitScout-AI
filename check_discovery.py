"""Offline tests by default. Add --live for one real Cambridge, UK query."""
import sys
from pathlib import Path
from unittest.mock import patch
import requests
from streamlit.testing.v1 import AppTest
from osm_shops import parse_shops, fetch_shops

if "--live" in sys.argv:
    try:
        shops, capped = fetch_shops(52.200, 0.117, 3)
    except (requests.RequestException, ValueError) as error:
        raise SystemExit(f"Live query unavailable ({type(error).__name__}: {error}). Try again later.")
    print("Overpass responded. Listings before distance filtering:", len(shops))
    sys.exit()

sample = {"elements": [
    {"type":"node","id":11,"lat":48.858,"lon":2.352,
     "tags":{"shop":"electronics","name":"Sample TV","website":"javascript:bad"}},
    {"type":"way","id":12,"center":{"lat":48.859,"lon":2.35},
     "tags":{"shop":"electronic_parts","name":"Sample Parts","website":"https://example.org"}},
    {"type":"node","id":13,"lat":48.869328,"lon":2.350482,
     "tags":{"shop":"electronics","name":"Letmeknow"}},
    {"type":"node","id":14,"lat":49.5,"lon":2.35,
     "tags":{"shop":"electronics","name":"Outside radius"}}
]}
shops, capped = parse_shops(sample)
assert len(shops) == 4 and not capped
assert not shops[0]["website"] and shops[1]["website"] == "https://example.org"
assert parse_shops({"elements":[]}) == ([],False)
try:
    parse_shops({"elements":[],"remark":"timeout"})
except ValueError:
    pass
else:
    raise AssertionError("Incomplete response accepted")

test = AppTest.from_file(str(Path(__file__).with_name("supplier_map.py")), default_timeout=30)
def count(n):
    assert not test.exception, test.exception
    assert test.subheader[0].value.startswith(str(n) + " "), test.subheader[0].value

with patch("requests.post") as post:
    post.return_value.json.return_value = sample
    test.run()
    count(3)
    assert not post.called
    test.button[1].click().run()
    count(5)
    test.button[1].click().run()
    assert post.call_count == 1
    test.checkbox[0].check().run()
    count(4)
    test.text_input[0].set_value("Sample").run()
    count(1)
    test.text_input[0].set_value("").run()
    test.selectbox[0].set_value(10).run()
    count(3)
    post.side_effect = requests.Timeout()
    test.button[1].click().run()
    count(3)
    assert test.warning
    post.side_effect = None
    post.return_value.json.return_value = {"elements":[]}
    test.button[1].click().run()
    count(3)
    assert test.info and not test.warning
print("Offline discovery checks passed.")

# Simulate a rate limit and verify the site keeps results for the same area.
with patch("requests.post") as post:
    test.selectbox[0].set_value(3).run()
    test.checkbox[0].uncheck().run()
    post.return_value.json.return_value = sample
    test.button[1].click().run()
    count(4)
    fetch_shops.clear()
    response = requests.Response()
    response.status_code = 429
    response.headers["Retry-After"] = "60"
    post.side_effect = requests.HTTPError(response=response)
    test.button[1].click().run()
    count(4)
    assert "429" in test.warning[0].value and "60 seconds" in test.warning[0].value
    test.selectbox[0].set_value(2).run()
    count(1)
    assert not test.warning
    post.side_effect = None
    post.return_value.json.return_value = {"remark":"Query timed out", "elements":[]}
    test.button[1].click().run()
    assert "query timed out" in test.warning[0].value
    post.return_value.json.return_value = sample
    test.button[1].click().run()
    assert not test.warning
print("Error messages, fallback and recovery passed.")

with patch("requests.post", side_effect=requests.Timeout()):
    test.text_input(key="city_query").set_value("Cambridge, UK").run()
    test.button[1].click().run()
    assert not test.exception, test.exception
    assert "live results unknown" in test.subheader[0].value
    assert "Network timeout" in test.warning[0].value
    assert "52.2" in test.get("link_button")[0].proto.url
print("Cambridge fallback passed.")
