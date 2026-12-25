#!/usr/bin/env python3
"""webextract: turn a web page into structured JSON, no browser, no LLM.

An assistant that opens pages in a cloud browser pays tokens for navigation,
screenshots and full page text. webextract fetches HTML once and pulls out
only the structured parts: title, headings, links, tables, prices, dates,
and JSON-LD blocks (the machine-readable data many sites already embed).
Field extraction by regex template, same idea as mailparse but for pages.
"""
import json, re, sys
from html.parser import HTMLParser

class _Text(HTMLParser):
    def __init__(self):
        super().__init__()
        self.title = ""; self.headings = []; self.links = []
        self._tag = None; self._buf = []
    def handle_starttag(self, tag, attrs):
        if tag in ("title", "h1", "h2", "h3"):
            self._tag = tag; self._buf = []
        if tag == "a":
            href = dict(attrs).get("href", "")
            if href.startswith("http"):
                self.links.append(href)
    def handle_data(self, data):
        if self._tag:
            self._buf.append(data)
    def handle_endtag(self, tag):
        if tag == self._tag:
            text = " ".join("".join(self._buf).split())
            if tag == "title":
                self.title = text
            elif text:
                self.headings.append(text)
            self._tag = None

def extract(html):
    parser = _Text(); parser.feed(html)
    json_ld = []
    for block in re.findall(r'<script[^>]*type="application/ld\+json"[^>]*>(.*?)</script>', html, re.S):
        try:
            json_ld.append(json.loads(block))
        except Exception:
            pass
    text = re.sub(r"<[^>]+>", " ", html)
    prices = sorted(set(re.findall(r"(?:[$€£¥]|HKD|CNY|JPY|USD)\s?[0-9,]+(?:\.[0-9]{2})?", text)))[:50]
    tables = []
    for table in re.findall(r"<table.*?</table>", html, re.S | re.I):
        rows = []
        for row in re.findall(r"<tr.*?</tr>", table, re.S | re.I):
            cells = [re.sub(r"<[^>]+>", "", c).strip()
                     for c in re.findall(r"<t[dh][^>]*>(.*?)</t[dh]>", row, re.S | re.I)]
            if cells:
                rows.append(cells)
        if rows:
            tables.append(rows)
    return {"title": parser.title, "headings": parser.headings[:30],
            "links": sorted(set(parser.links))[:100], "prices": prices,
            "tables": tables[:10], "json_ld": json_ld}

def extract_fields(html, template):
    """Template: {field: regex} — first capture group wins."""
    text = re.sub(r"<[^>]+>", " ", html)
    out = {}
    for field, pattern in template.items():
        m = re.search(pattern, text, re.I | re.S)
        out[field] = m.group(1).strip() if m and m.groups() else None
    return out

# --- optional JS-render fallback via the chrome-devtools CLI ---
# Static extraction returns little on client-rendered pages. When that
# happens and Google's chrome-devtools CLI (npm: chrome-devtools-mcp) is
# installed, render the page in a real Chrome and extract from the DOM.
# Core stays zero-dependency: no CLI, no fallback, static result returned.
# Override the command with WEBEXTRACT_CHROME_DEVTOOLS_CMD (e.g. a wrapper
# that sets --no-usage-statistics / --no-performance-crux / proxy flags).

def needs_render(data):
    """Heuristic: extraction found essentially nothing structured."""
    return not data["headings"] and not data["json_ld"] and not data["tables"]

def _cli_cmd():
    import os, shlex, shutil
    override = os.environ.get("WEBEXTRACT_CHROME_DEVTOOLS_CMD")
    if override:
        return shlex.split(override)
    found = shutil.which("chrome-devtools")
    return [found] if found else None

def render_html(url, timeout=120):
    """Return rendered outerHTML via chrome-devtools CLI, or None."""
    import subprocess
    cmd = _cli_cmd()
    if not cmd:
        return None
    def run(*args):
        return subprocess.run(cmd + list(args), capture_output=True,
                              text=True, timeout=timeout)
    started = False
    try:
        status = run("status")
        if "daemon is running" not in status.stdout:
            if run("start").returncode != 0:
                return None
            started = True
        if run("navigate_page", "1", "--url", url).returncode != 0:
            return None
        r = run("evaluate_script", "() => document.documentElement.outerHTML",
                "--pageId", "1", "--output-format", "json")
        if r.returncode != 0:
            return None
        message = json.loads(r.stdout).get("message", "")
        m = re.search(r"```json\n(.*)\n```", message, re.S)
        return json.loads(m.group(1)) if m else None
    except Exception:
        return None
    finally:
        if started:
            try:
                run("stop")
            except Exception:
                pass

def extract_url(url, render="auto", timeout=30):
    """Fetch + extract. render: auto (fallback when empty), always, never.
    Result gains "_rendered": True when the browser fallback produced it."""
    import urllib.request
    html = urllib.request.urlopen(url, timeout=timeout).read().decode("utf-8", "ignore")
    data = extract(html)
    if render == "always" or (render == "auto" and needs_render(data)):
        rendered = render_html(url)
        if rendered:
            data = extract(rendered)
            data["_rendered"] = True
            return data
    data["_rendered"] = False
    return data

if __name__ == "__main__":
    args = sys.argv[1:]
    if args and args[0] == "--url":
        render = "auto"
        if "--render" in args:
            i = args.index("--render"); render = args[i + 1]; del args[i:i + 2]
        print(json.dumps(extract_url(args[1], render=render),
                         ensure_ascii=False, indent=2))
    else:
        html = open(args[0]).read() if args else sys.stdin.read()
        print(json.dumps(extract(html), ensure_ascii=False, indent=2))

# --- diff-alert: watch a page, report only what changed ---
def diff_alert(url, state_file):
    import hashlib, os, urllib.request, difflib
    html = urllib.request.urlopen(url, timeout=30).read().decode("utf-8", "ignore")
    data = extract(html)
    snap = json.dumps(data, ensure_ascii=False, sort_keys=True, indent=1)
    h = hashlib.sha256(snap.encode()).hexdigest()
    old = open(state_file).read() if os.path.exists(state_file) else None
    open(state_file, "w").write(snap)
    if old is None:
        return {"changed": False, "first_run": True, "hash": h}
    if old == snap:
        return {"changed": False, "hash": h}
    diff = "\n".join(difflib.unified_diff(old.splitlines(), snap.splitlines(), lineterm="", n=1))
    return {"changed": True, "hash": h, "diff": diff[:8000]}
