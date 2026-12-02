"""API checks on endpoints discovered from real site traffic. GET/OPTIONS/HEAD only."""
import json
import re
import pytest
from config import BASE_URL, API_TOKEN, API_BUDGET_MS
from helpers import http, STACK_RE

PRIVATE_HINT = re.compile(r"/(me|profile|user|users|account|applications?|dashboard|saved|resume)\b", re.I)


@pytest.fixture
def endpoints(api_endpoints):
    if not api_endpoints:
        pytest.skip("Blocked: no XHR/fetch GET endpoints discovered on public pages")
    return api_endpoints


def test_tc040_endpoints_status_and_json_valid(endpoints):
    bad = []
    for u in endpoints[:15]:
        r = http("GET", u)
        if r.status_code >= 500:
            bad.append((u, r.status_code))
        elif r.status_code == 200 and "json" in r.headers.get("content-type", ""):
            try:
                r.json()
            except ValueError:
                bad.append((u, "invalid JSON body"))
    assert not bad, bad


def test_tc041_api_response_time(endpoints):
    slow = []
    for u in endpoints[:10]:
        ms = http("GET", u).elapsed.total_seconds() * 1000
        if ms > API_BUDGET_MS:
            slow.append((u, round(ms)))
    assert not slow, f"Slower than {API_BUDGET_MS}ms: {slow}"


def test_tc042_options_head_do_not_error(endpoints):
    bad = []
    for u in endpoints[:8]:
        for m in ("OPTIONS", "HEAD"):
            code = http(m, u).status_code
            if code >= 500:
                bad.append((m, u, code))
    assert not bad, bad


def test_tc043_security_headers_present():
    r = http("GET", BASE_URL)
    missing = [h for h in ("Strict-Transport-Security", "X-Content-Type-Options") if h not in r.headers]
    if "Content-Security-Policy" not in r.headers and "X-Frame-Options" not in r.headers:
        missing.append("Content-Security-Policy or X-Frame-Options")
    assert not missing, f"Missing security headers: {missing}"


def test_tc044_malformed_query_handled(endpoints):
    bad = []
    for u in endpoints[:8]:
        base = u.split("?")[0]
        for q in ("?page=abc", "?limit=-1", "?id=%00", "?q='"):
            r = http("GET", base + q)
            if r.status_code >= 500 or STACK_RE.search(r.text[:5000]):
                bad.append((base + q, r.status_code))
    assert not bad, f"5xx or leaked internals on bad input: {bad}"


def test_tc045_auth_enforced_on_private_endpoints(endpoints):
    if not API_TOKEN:
        pytest.skip("Blocked: no API_TOKEN of an authorized test account supplied")
    bad = []
    for u in endpoints[:15]:
        authed = http("GET", u, headers={"Authorization": f"Bearer {API_TOKEN}"})
        anon = http("GET", u)
        if authed.status_code >= 500:
            bad.append((u, "5xx with token"))
        if PRIVATE_HINT.search(u) and anon.status_code == 200:
            bad.append((u, "private-looking endpoint returns 200 without auth"))
    assert not bad, bad


def test_tc046_get_responses_consistent(endpoints):
    diff = []
    for u in endpoints[:5]:
        a, b = http("GET", u), http("GET", u)
        if a.status_code == 200 and b.status_code == 200 and a.text != b.text:
            diff.append(u)
    assert not diff, f"Two identical GETs returned different bodies (check if volatile fields): {diff}"
