"""Authentication, session and access-control checks (non-destructive)."""
import re
import pytest
from config import BASE_URL, TEST_EMAIL, TEST_PASSWORD
from helpers import (open_login, fields, submit, is_logged_in,
                     ERR_RE, MSG_RE)

needs_creds = pytest.mark.skipif(
    not (TEST_EMAIL and TEST_PASSWORD),
    reason="Blocked: no authorized test account supplied (set TEST_EMAIL/TEST_PASSWORD in .env)")


@pytest.fixture
def login_page(page):
    if not open_login(page):
        pytest.skip("Blocked: login entry point not found")
    if page.locator("input[type=password]").count() == 0:
        pytest.skip("Blocked: no password field (login may be OTP/SSO based) - test manually")
    return page


def test_tc010_login_entry_reachable(page):
    assert open_login(page), "Could not find a login link/button or /login route"


def test_tc011_empty_submit_blocked(login_page):
    p = login_page
    submit(p)
    assert p.locator("input[type=password]").first.is_visible()
    assert not is_logged_in(p)
    btn_disabled = p.locator("form button[type=submit]:visible").last.is_disabled()
    ok = btn_disabled or p.locator("input:invalid").count() > 0 or p.get_by_text(MSG_RE).count() > 0
    assert ok, "No validation feedback or disabled submit for empty login form"


def test_tc012_invalid_credentials_rejected(login_page):
    p = login_page
    user, pw = fields(p)
    user.fill("qa.invalid.user@example.com")
    pw.fill("Wrong#Pass123")
    submit(p)
    assert not is_logged_in(p), "Logged in with invalid credentials!"
    assert p.get_by_text(ERR_RE).count() > 0, "No error message for invalid credentials"


def test_tc013_overlong_input_handled(login_page):
    p = login_page
    server_errors = []
    p.on("response", lambda r: server_errors.append((r.status, r.url)) if r.status >= 500 else None)
    user, pw = fields(p)
    user.fill("a" * 300 + "@example.com")
    pw.fill("P" * 1000)
    submit(p)
    assert not server_errors, f"5xx on over-long input: {server_errors}"
    assert not is_logged_in(p)


def test_tc014_password_field_masked(login_page):
    assert login_page.locator("input[type=password]").first.get_attribute("type") == "password"


def test_tc015_script_payload_not_executed(login_page):
    p = login_page
    fired = []
    p.on("dialog", lambda d: (fired.append(d.message), d.dismiss()))
    user, pw = fields(p)
    user.fill("<script>alert(1)</script>")
    pw.fill("<img src=x onerror=alert(2)>")
    submit(p)
    assert not fired, f"Script payload executed: {fired}"


@needs_creds
def test_tc016_valid_login(login_page):
    p = login_page
    user, pw = fields(p)
    user.fill(TEST_EMAIL)
    pw.fill(TEST_PASSWORD)
    submit(p)
    p.wait_for_load_state("networkidle")
    assert is_logged_in(p), "Valid login did not reach a logged-in state"


@needs_creds
def test_tc017_session_ends_when_storage_cleared(login_page):
    p = login_page
    user, pw = fields(p)
    user.fill(TEST_EMAIL); pw.fill(TEST_PASSWORD); submit(p)
    p.wait_for_load_state("networkidle")
    if not is_logged_in(p):
        pytest.skip("Blocked: could not log in")
    p.context.clear_cookies()
    p.evaluate("localStorage.clear(); sessionStorage.clear()")
    p.reload(wait_until="networkidle")
    assert not is_logged_in(p), "Still logged in after clearing cookies/storage"


@needs_creds
def test_tc018_logout_works(login_page):
    p = login_page
    user, pw = fields(p)
    user.fill(TEST_EMAIL); pw.fill(TEST_PASSWORD); submit(p)
    p.wait_for_load_state("networkidle")
    if not is_logged_in(p):
        pytest.skip("Blocked: could not log in")
    p.get_by_role("link", name=re.compile(r"log\s?out|sign\s?out", re.I)).or_(
        p.get_by_role("button", name=re.compile(r"log\s?out|sign\s?out", re.I))).first.click()
    p.wait_for_load_state("networkidle")
    assert not is_logged_in(p)


@pytest.mark.parametrize("path", ["/dashboard", "/profile", "/admin"])
def test_tc019_protected_routes_need_auth(page, path):
    """Heuristic: unauthenticated visit should redirect to login or be denied."""
    resp = page.goto(BASE_URL + path, wait_until="networkidle")
    status = resp.status if resp else 0
    redirected_to_login = bool(re.search(r"login|signin|auth", page.url, re.I))
    login_shown = page.locator("input[type=password]").count() > 0
    denied = status in (401, 403, 404)
    assert redirected_to_login or login_shown or denied, \
        f"{path} reachable without auth (status {status}, url {page.url}) - verify manually"
