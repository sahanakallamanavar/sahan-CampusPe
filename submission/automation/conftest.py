import json
import pytest
from config import REPORTS, BASE_URL

RESULTS = []
STATUS = {"passed": "Pass", "failed": "Fail", "skipped": "Blocked"}


@pytest.hookimpl(hookwrapper=True)
def pytest_runtest_makereport(item, call):
    outcome = yield
    rep = outcome.get_result()
    counted = rep.when == "call" or (rep.when == "setup" and (rep.skipped or rep.failed))
    if not counted:
        return
    detail = ""
    if rep.failed:
        detail = rep.longreprtext[-1000:]
    elif rep.skipped and isinstance(rep.longrepr, tuple):
        detail = str(rep.longrepr[2]).replace("Skipped: ", "")
    RESULTS.append({
        "test": item.nodeid,
        "status": STATUS[rep.outcome],
        "detail": detail,
        "duration_s": round(rep.duration, 2),
    })


def pytest_sessionfinish(session):
    REPORTS.mkdir(exist_ok=True)
    (REPORTS / "results.json").write_text(json.dumps(RESULTS, indent=2))


@pytest.fixture(scope="session")
def api_endpoints(browser):
    """Discover real XHR/fetch GET endpoints by browsing the site (read-only)."""
    ctx = browser.new_context()
    page = ctx.new_page()
    seen = {}

    def on_response(r):
        if r.request.resource_type in ("fetch", "xhr") and r.request.method == "GET" and r.url.startswith(("http://", "https://")):
            seen[r.url.split("#")[0]] = r.status

    page.on("response", on_response)
    urls = [BASE_URL]
    sm = REPORTS / "site_map.json"
    if sm.exists():
        urls += [row["url"] for row in json.loads(sm.read_text()) if row.get("status") == 200][:8]
    for u in dict.fromkeys(urls):
        try:
            page.goto(u, wait_until="networkidle", timeout=30000)
        except Exception:
            pass
    ctx.close()
    (REPORTS / "api_endpoints.json").write_text(json.dumps(seen, indent=2))
    return list(seen)
