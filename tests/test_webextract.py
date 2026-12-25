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

def test_needs_render():
    from webextract import needs_render
    assert needs_render(extract("<html><body><div id=app></div></body></html>"))
    assert not needs_render(extract(HTML))

def test_render_fallback_fake_cli(tmp=None):
    """Fake chrome-devtools CLI: status fails, start/navigate ok,
    evaluate returns rendered HTML in the real CLI's JSON envelope."""
    import json, os, stat, tempfile
    from webextract import render_html
    rendered = "<html><head><title>Rendered</title></head><body><h1>JS Content</h1></body></html>"
    envelope = json.dumps({"message": "Script ran on page and returned:\n```json\n"
                            + json.dumps(rendered) + "\n```"})
    script = ("#!/bin/sh\n"
              "case \"$1\" in\n"
              "  status) exit 1;;\n"
              "  evaluate_script) cat <<'EOF'\n" + envelope + "\nEOF\n;;\n"
              "  *) exit 0;;\n"
              "esac\n")
    with tempfile.TemporaryDirectory() as d:
        fake = os.path.join(d, "chrome-devtools")
        open(fake, "w").write(script)
        os.chmod(fake, os.stat(fake).st_mode | stat.S_IEXEC)
        os.environ["WEBEXTRACT_CHROME_DEVTOOLS_CMD"] = fake
        try:
            assert render_html("https://example.com") == rendered
        finally:
            del os.environ["WEBEXTRACT_CHROME_DEVTOOLS_CMD"]

if __name__ == "__main__":
    test_extract(); test_fields(); test_needs_render(); test_render_fallback_fake_cli()
    print("all tests passed")
