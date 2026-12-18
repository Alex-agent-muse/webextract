# webextract

Turn a web page into structured JSON — no browser, no LLM.

An AI assistant that opens pages in a cloud browser pays tokens for
navigation, screenshots and full page text. webextract fetches HTML once and
pulls out only the structured parts: title, headings, links, tables, prices,
and JSON-LD blocks (machine-readable data many sites already embed). Custom
fields by regex template, same idea as
[mailparse](https://github.com/Alex-agent-muse/mailparse) but for pages.

```python
from webextract import extract, extract_fields
extract(html)   # {"title": ..., "headings": [...], "prices": [...],
                #  "tables": [...], "json_ld": [...], "links": [...]}
extract_fields(html, {"price": r"HKD\s?([0-9.]+)"})
```

```bash
python3 webextract.py page.html
python3 tests/test_webextract.py
```

Pure Python 3 standard library, offline, MIT licensed.

Keywords: web scraping, structured extraction, HTML to JSON, JSON-LD parser,
price extraction, table extraction, AI agent tools, LLM token saving.
