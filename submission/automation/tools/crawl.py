"""Gentle same-origin crawler -> reports/site_map.json (helps test planning)."""
import json, re, sys, time, pathlib
from urllib.parse import urljoin, urlparse, urldefrag
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1]))
from playwright.sync_api import sync_playwright
from config import BASE_URL, REPORTS

SKIP = re.compile(r"logout|signout|sign-out|delete|remove|apply|unsubscribe|payment|checkout|"
                  r"\.(pdf|zip|png|jpe?g|svg|docx?)$", re.I)
JS = """() => ({
  title: document.title,
  h1: [...document.querySelectorAll('h1')].map(e => e.innerText.trim()).slice(0, 3),
  forms: document.querySelectorAll('form').length,
  inputs: document.querySelectorAll('input, select, textarea').length,
  buttons: [...document.querySelectorAll('button')].map(b => b.innerText.trim()).filter(Boolean).slice(0, 12),
  links: [...document.querySelectorAll('a[href]')].map(a => a.getAttribute('href'))
})"""


def crawl(max_pages=25, delay=0.5):
    host = urlparse(BASE_URL).netloc
    queue, seen, rows = [BASE_URL], set(), []
    with sync_playwright() as pw:
        browser = pw.chromium.launch()
        page = browser.new_page()
        while queue and len(rows) < max_pages:
            url = queue.pop(0)
            if url in seen:
                continue
            seen.add(url)
            try:
                resp = page.goto(url, wait_until="networkidle", timeout=30000)
                info = page.evaluate(JS)
            except Exception as e:
                rows.append({"url": url, "status": None, "error": str(e)[:200]})
                continue
            rows.append({"url": url, "status": resp.status if resp else None,
                         **{k: v for k, v in info.items() if k != "links"}})
            for h in info["links"]:
                if not h or h.startswith(("mailto:", "tel:", "javascript:", "#")):
                    continue
                u = urldefrag(urljoin(url, h))[0]
                if urlparse(u).netloc == host and not SKIP.search(u) and u not in seen:
                    queue.append(u)
            time.sleep(delay)
        browser.close()
    (REPORTS / "site_map.json").write_text(json.dumps(rows, indent=2))
    print(f"Crawled {len(rows)} pages -> reports/site_map.json")


if __name__ == "__main__":
    crawl()
