"""CampusPe-specific functional, navigation, search/filter, and modal tests (read-only)."""
import re
from config import BASE_URL
from helpers import open_login


def test_tc050_jobs_page_loads_and_lists_jobs(page):
    resp = page.goto(f"{BASE_URL}/jobs", wait_until="networkidle")
    assert resp and resp.status == 200
    assert page.get_by_role("heading", name=re.compile(r"Job Search", re.I)).count() > 0


def test_tc051_jobs_search_and_filter(page):
    errors = []
    page.on("response", lambda r: errors.append((r.status, r.url)) if r.status >= 500 else None)
    page.goto(f"{BASE_URL}/jobs", wait_until="networkidle")
    loc = page.locator('input[placeholder="Location"]')
    assert loc.count() > 0, "Location filter input missing on /jobs"
    loc.first.fill("Bengaluru")
    ft_btn = page.get_by_role("button", name=re.compile(r"Full-Time", re.I))
    if ft_btn.count():
        ft_btn.first.click()
        page.wait_for_timeout(800)
    assert not errors, f"5xx errors during job search/filter: {errors}"


def test_tc052_navigation_to_jobs_from_home(page):
    page.goto(BASE_URL, wait_until="networkidle")
    jobs_btn = page.get_by_role("button", name=re.compile(r"^Jobs$", re.I)).or_(
        page.get_by_role("link", name=re.compile(r"^Jobs$", re.I))
    )
    assert jobs_btn.count() > 0, "Jobs navigation button/link missing on home"
    jobs_btn.first.click()
    page.wait_for_load_state("networkidle")
    assert "/jobs" in page.url


def test_tc053_signup_modal_opens(page):
    page.goto(BASE_URL, wait_until="networkidle")
    su = page.get_by_role("button", name=re.compile(r"Sign Up", re.I)).or_(
        page.get_by_role("link", name=re.compile(r"Sign Up", re.I))
    )
    assert su.count() > 0, "Sign Up button missing on home"
    su.first.click()
    page.wait_for_timeout(1000)
    assert page.locator("input[type=email], input[type=password]").count() > 0, "Sign Up form did not open"


def test_tc054_login_modal_sso_and_forgot_password(page):
    assert open_login(page)
    assert page.get_by_role("button", name=re.compile(r"Continue with Google", re.I)).count() > 0
    assert page.get_by_role("button", name=re.compile(r"Forgot password", re.I)).or_(
        page.get_by_role("link", name=re.compile(r"Forgot password", re.I))
    ).count() > 0


def test_tc055_jobs_responsive_mobile_no_overflow(page):
    page.set_viewport_size({"width": 375, "height": 812})
    page.goto(f"{BASE_URL}/jobs", wait_until="networkidle")
    overflow = page.evaluate("document.documentElement.scrollWidth > document.documentElement.clientWidth")
    assert not overflow, "Horizontal overflow on /jobs at 375px mobile width"
