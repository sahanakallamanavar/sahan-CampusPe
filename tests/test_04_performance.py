"""Light, non-intrusive page performance checks (single page loads only)."""
import json
import pytest
from config import BASE_URL, LOAD_BUDGET_MS, REPORTS


def test_tc030_page_load_time(page):
    page.goto(BASE_URL, wait_until="load")
    page.wait_for_timeout(300)
    t = page.evaluate("""(() => {
        const n = performance.getEntriesByType('navigation')[0];
        return {ttfb: n.responseStart, dcl: n.domContentLoadedEventEnd, load: n.loadEventEnd};
    })()""")
    (REPORTS / "perf_navigation.json").write_text(json.dumps(t, indent=2))
    assert t["load"] <= LOAD_BUDGET_MS, f"Load {t['load']:.0f}ms > budget {LOAD_BUDGET_MS}ms ({t})"


def test_tc031_largest_contentful_paint(page, browser_name):
    if browser_name != "chromium":
        pytest.skip("Blocked: LCP API only available in Chromium")
    page.goto(BASE_URL, wait_until="load")
    lcp = page.evaluate("""() => new Promise(res => {
        new PerformanceObserver(l => { const e = l.getEntries(); res(e[e.length-1].startTime); })
            .observe({type: 'largest-contentful-paint', buffered: true});
        setTimeout(() => res(null), 4000);
    })""")
    assert lcp is not None, "LCP not reported"
    assert lcp <= 2500, f"LCP {lcp:.0f}ms exceeds 2500ms (Google 'good' threshold)"


def test_tc032_page_weight(page):
    page.goto(BASE_URL, wait_until="networkidle")
    total = page.evaluate(
        "performance.getEntriesByType('resource').reduce((s, r) => s + (r.transferSize || 0), 0)")
    mb = total / 1_048_576
    assert mb <= 5, f"Home page transfers {mb:.1f} MB (budget 5 MB)"
