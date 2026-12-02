"""Smoke / regression: is the site up and basically healthy?"""
from urllib.parse import urljoin, urlparse
import re
from config import BASE_URL
from helpers import http, STACK_RE


def test_tc001_home_loads(page):
    resp = page.goto(BASE_URL, wait_until="domcontentloaded")
    assert resp and resp.status < 400, f"Home returned {resp.status if resp else None}"
    assert page.title().strip(), "Page has an empty <title>"


def test_tc002_no_console_errors(page):
    errors = []
    page.on("console", lambda m: errors.append(m.text) if m.type == "error" else None)
    page.on("pageerror", lambda e: errors.append(str(e)))
    page.goto(BASE_URL, wait_until="networkidle")
    assert not errors, f"Console/JS errors: {errors[:5]}"


def test_tc003_no_failed_requests(page):
    failed = []
    page.on("response", lambda r: failed.append((r.status, r.url)) if r.status >= 400 else None)
    page.goto(BASE_URL, wait_until="networkidle")
    assert not failed, f"Failed network requests: {failed[:8]}"


def test_tc004_http_redirects_to_https():
    r = http("GET", BASE_URL.replace("https://", "http://"), allow_redirects=True)
    assert r.url.startswith("https://"), f"HTTP not redirected to HTTPS (ended at {r.url})"


def test_tc005_internal_links_not_broken(page):
    page.goto(BASE_URL, wait_until="networkidle")
    host = urlparse(BASE_URL).netloc
    hrefs = page.eval_on_selector_all("a[href]", "els => els.map(e => e.getAttribute('href'))")
    links = set()
    for h in hrefs:
        if not h or h.startswith(("mailto:", "tel:", "javascript:", "#")):
            continue
        u = urljoin(BASE_URL + "/", h).split("#")[0]
        if urlparse(u).netloc == host and not re.search(r"logout|delete|apply", u, re.I):
            links.add(u)
    broken = []
    for u in sorted(links)[:30]:
        r = http("GET", u)
        if r.status_code >= 400:
            broken.append((r.status_code, u))
    assert not broken, f"Broken internal links: {broken}"


def test_tc006_unknown_url_handled_gracefully():
    r = http("GET", BASE_URL + "/this-page-does-not-exist-qa-check")
    assert r.status_code in (404, 200), f"Unexpected status {r.status_code}"
    assert not STACK_RE.search(r.text[:5000]), "Error page leaks technical details"
    assert r.status_code != 500
