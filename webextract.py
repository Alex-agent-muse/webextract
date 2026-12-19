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

if __name__ == "__main__":
    html = open(sys.argv[1]).read() if len(sys.argv) > 1 else sys.stdin.read()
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
