"""UI / UX / accessibility / responsive / cross-browser (run with --browser flags)."""
import json
import pytest
from config import BASE_URL, VIEWPORTS, REPORTS

AXE = "https://cdnjs.cloudflare.com/ajax/libs/axe-core/4.9.1/axe.min.js"


@pytest.mark.parametrize("vp", list(VIEWPORTS))
def test_tc020_no_horizontal_overflow(page, vp):
    w, h = VIEWPORTS[vp]
    page.set_viewport_size({"width": w, "height": h})
    page.goto(BASE_URL, wait_until="networkidle")
    sw = page.evaluate("document.documentElement.scrollWidth")
    assert sw <= w + 1, f"Horizontal scroll at {vp} ({w}px): content width {sw}px"


def test_tc021_images_have_alt_text(page):
    page.goto(BASE_URL, wait_until="networkidle")
    missing = page.eval_on_selector_all(
        "img", "els => els.filter(e => !e.hasAttribute('alt')).map(e => e.src)")
    assert not missing, f"{len(missing)} images without alt: {missing[:5]}"


def test_tc022_document_basics(page):
    page.goto(BASE_URL, wait_until="domcontentloaded")
    problems = []
    if not page.get_attribute("html", "lang"):
        problems.append("missing <html lang>")
    if page.locator("meta[name=viewport]").count() == 0:
        problems.append("missing viewport meta")
    if page.locator("h1").count() == 0:
        problems.append("no <h1> on page")
    assert not problems, problems


def test_tc023_keyboard_focus_moves(page):
    page.goto(BASE_URL, wait_until="networkidle")
    tags = []
    for _ in range(6):
        page.keyboard.press("Tab")
        tags.append(page.evaluate("document.activeElement.tagName"))
    assert any(t != "BODY" for t in tags), "Keyboard Tab does not reach any element"


def test_tc024_axe_accessibility_scan(page, browser_name):
    page.goto(BASE_URL, wait_until="networkidle")
    try:
        page.add_script_tag(url=AXE)
    except Exception:
        pytest.skip("Blocked: axe-core could not be loaded (network/CSP)")
    res = page.evaluate(
        "axe.run().then(r => r.violations.map(v => "
        "({id: v.id, impact: v.impact, help: v.help, nodes: v.nodes.length})))")
    (REPORTS / f"axe_{browser_name}.json").write_text(json.dumps(res, indent=2))
    serious = [v for v in res if v["impact"] in ("critical", "serious")]
    assert not serious, f"{len(serious)} serious/critical a11y issues: {serious}"
