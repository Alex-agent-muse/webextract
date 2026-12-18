import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent.parent))
from webextract import extract, extract_fields

HTML = """<html><head><title>Hotel Deal</title>
<script type="application/ld+json">{"@type":"Hotel","name":"Test Hotel"}</script></head>
<body><h1>Test Hotel</h1><h2>Rooms</h2>
<p>From HKD 699.23 per night</p>
<a href="https://example.com/book">Book</a>
<table><tr><th>Date</th><th>Price</th></tr><tr><td>Dec 20</td><td>699</td></tr></table>
</body></html>"""

def test_extract():
    r = extract(HTML)
    assert r["title"] == "Hotel Deal"
    assert "Test Hotel" in r["headings"]
    assert any("699" in p for p in r["prices"])
    assert r["tables"][0][1] == ["Dec 20", "699"]
    assert r["json_ld"][0]["name"] == "Test Hotel"

def test_fields():
    r = extract_fields(HTML, {"price": r"HKD\s?([0-9.]+)"})
    assert r["price"] == "699.23"

if __name__ == "__main__":
    test_extract(); test_fields()
    print("all tests passed")
