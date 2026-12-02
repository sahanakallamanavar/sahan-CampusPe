import re
import requests
from config import BASE_URL

UA = {"User-Agent": "CampusPe-QA-Intern/1.0 (authorized pre-prod testing)"}
LOGIN_RE = re.compile(r"log\s?in|sign\s?in", re.I)
LOGOUT_RE = re.compile(r"log\s?out|sign\s?out", re.I)
ERR_RE = re.compile(r"invalid|incorrect|wrong|not found|failed|error|unauthori", re.I)
MSG_RE = re.compile(r"required|invalid|enter|empty|please|must", re.I)
STACK_RE = re.compile(
    r"Traceback|SQLException|SequelizeDatabaseError|MongoServerError|"
    r"at\s+\S+\s+\(.*:\d+:\d+\)|stack\s?trace|ECONNREFUSED", re.I)


def http(method, url, **kw):
    """Plain HTTP call with sane defaults (timeout, UA). Never used for load."""
    kw.setdefault("timeout", 15)
    headers = dict(UA)
    headers.update(kw.pop("headers", {}))
    return requests.request(method, url, headers=headers, **kw)


def open_login(page):
    """Try to reach a login form. Returns True if found."""
    page.goto(BASE_URL, wait_until="domcontentloaded")
    el = page.get_by_role("link", name=LOGIN_RE).or_(page.get_by_role("button", name=LOGIN_RE))
    if el.count():
        el.first.click()
        page.wait_for_load_state("networkidle")
        return True
    for path in ("/login", "/signin", "/auth/login"):
        r = page.goto(BASE_URL + path, wait_until="domcontentloaded")
        if r and r.status < 400 and page.locator("input[type=password]").count():
            return True
    return False


def fields(page):
    pw = page.locator("input[type=password]").first
    user = page.locator(
        "input[type=email], input[name*=email i], input[name*=user i], "
        "input[type=text], input[type=tel]").first
    return user, pw


def submit(page):
    btn = page.locator("form button[type=submit]:visible, form input[type=submit]:visible")
    if btn.count():
        target = btn.last
        if target.is_enabled():
            target.click()
    else:
        target = page.get_by_role("button", name=LOGIN_RE).last
        if target.is_enabled():
            target.click()
    page.wait_for_timeout(1500)


def is_logged_in(page):
    return page.get_by_role("link", name=LOGOUT_RE).or_(
        page.get_by_role("button", name=LOGOUT_RE)).count() > 0
