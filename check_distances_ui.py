"""Verify the offline direction view independently of external scripts."""
from unittest.mock import patch
from map_ui import compass

rows = [dict(name="East & West", lat=0, lon=-179, km=222.39),
        dict(name="North",lat=1,lon=179,km=111.19),
        dict(name="<here>",lat=0,lon=179,km=0)]
with patch("map_ui.st.html") as html, patch("map_ui.st.caption"):
    compass(rows,(0,179))
    result = html.call_args.args[0]
    assert "222.39 km · E" in result and "111.19 km · N" in result
    assert "0.00 km · Here" in result and "3. &lt;here&gt;" in result
    assert result.index("3. &lt;here&gt;") < result.index("1. East &amp; West")
print("Distances, directions, matching shop numbers and escaped names passed.")
