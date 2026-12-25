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

## Limitations and recommended use

webextract is a cheap first layer, not a browser replacement:

- **No JavaScript execution** in the static path. Pages rendered
  client-side return little or no content — unless the optional
  chrome-devtools CLI fallback below is installed, in which case
  `extract_url` renders them in a real Chrome.
- **No browser fingerprint.** Anti-bot systems (Cloudflare and similar)
  will block plain fetches. A 403/challenge page means: stop, do not retry
  harder — escalate to a real browser instead.
- **No login/session handling.** Authenticated pages are out of scope.

Works well on: static pages, documentation, news, government/airline
notices, and pages embedding JSON-LD.

Recommended escalation ladder:
1. webextract (free, instant)
2. Real browser automation (JS + fingerprint) for blocked/rendered pages
3. Residential proxy + real browser only where the task justifies it

Be a polite scraper: identify your user agent with a contact address,
rate-limit requests, respect robots.txt, cache results, and never hammer a
site that has already said no.

## Optional JS-render fallback (chrome-devtools CLI)

Client-rendered pages extract to almost nothing statically. Install
Google's `chrome-devtools` CLI and `extract_url` gains a real-browser
render path:

```bash
npm install -g chrome-devtools-mcp   # provides the `chrome-devtools` command
chrome-devtools --version
```

With the CLI on PATH, `extract_url` can render the page in a real Chrome and extract from the
rendered DOM — still structured JSON, still no LLM:

```python
from webextract import extract_url
extract_url("https://example.com")                    # render="auto": fallback only when static extraction is empty
extract_url("https://example.com", render="always")   # always render
extract_url("https://example.com", render="never")    # static only
# result gains "_rendered": True/False
```

```bash
python3 webextract.py --url https://example.com            # auto
python3 webextract.py --url https://example.com --render always
```

No CLI installed → static result, unchanged. Point
`WEBEXTRACT_CHROME_DEVTOOLS_CMD` at a wrapper to control how Chrome starts
(proxy, executable path, `--no-usage-statistics`, `--no-performance-crux`).
The daemon is started only if not already running, and stopped afterwards
only if this call started it.

## diff-alert
Watch a page and report only changes: `diff_alert(url, state_file)` returns
`{changed, diff}`. First run saves a snapshot; later runs diff against it.
Use for price/policy/schedule pages on a cron — no change, no tokens.
