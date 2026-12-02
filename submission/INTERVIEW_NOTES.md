# CampusPe QA Assignment — Interview & Demo Notes

## 1. How the Framework Works
- **Tech Stack:** Python 3.12 + `pytest` + `pytest-playwright` (Chromium, Firefox, WebKit) + `requests` + `openpyxl`.
- **Configuration (`config.py`):** Loads `BASE_URL`, `TEST_EMAIL`, `TEST_PASSWORD`, `API_TOKEN`, and performance budgets (`LOAD_BUDGET_MS=4000`, `API_BUDGET_MS=2000`) from `.env`.
- **Fixtures & Hooks (`conftest.py`):**
  - `pytest_runtest_makereport` & `pytest_sessionfinish` record every test outcome (`Pass`, `Fail`, `Blocked`) into `reports/results.json`.
  - `api_endpoints` passively sniffs `fetch`/`xhr` `GET` requests (filtering `http://`/`https://` to exclude `blob:` URLs) into `reports/api_endpoints.json`.
- **Crawler (`tools/crawl.py`):** Same-origin Playwright crawler that maps reachable pages, titles, forms, inputs, and buttons into `reports/site_map.json`.
- **Reporter (`tools/make_reports.py`):** Combines `PLAN`, `CASES`, `reports/results.json`, `reports/manual_results.json`, `site_map.json`, and `api_endpoints.json` into `CampusPe_QA_Report.xlsx` and `QA_Summary.md`.

## 2. Why Each Test Module Exists
- `tests/test_01_smoke.py` (`TC001`–`TC006`): Verifies home page load, zero console/network errors, HTTPS redirect, internal link integrity, and 404 handling.
- `tests/test_02_auth.py` (`TC010`–`TC019`): Tests modal Sign In reachability, empty-submit blocking (disabled submit button), invalid credentials, overlong input, password masking, non-destructive XSS check, and protected-route access control.
- `tests/test_03_ui_ux.py` (`TC020`–`TC024`): Checks responsive overflow at `375/768/1366/1920`, image `alt` attributes, `lang`/`viewport`/`h1`, keyboard Tab navigation, and `axe-core` accessibility.
- `tests/test_04_performance.py` (`TC030`–`TC032`): Measures Navigation Timing (`load <= 4000ms`), Chromium LCP (`<= 2500ms`), and page weight (`<= 5 MB`).
- `tests/test_05_api.py` (`TC040`–`TC046`): Read-only (`GET`/`OPTIONS`/`HEAD`) validation of status codes, JSON validity, response time, malformed query params, auth enforcement, and data consistency.
- `tests/test_06_campuspe_flows.py` (`TC050`–`TC055`): CampusPe-specific flows for `/jobs` feed, Location & Full-Time filters, Home-to-Jobs navigation, Sign Up modal, Google SSO / Forgot password presence, and mobile `/jobs` responsiveness.

## 3. How to Run a Live Demo
```powershell
cd campuspe_qa
.\.venv\Scripts\activate
pytest tests/test_06_campuspe_flows.py --browser chromium --headed --slowmo 300
```
To regenerate reports:
```powershell
python tools/make_reports.py
```

## 4. Likely Interview Questions & Answers
1. **Why did you mark some tests as Blocked instead of Failing them?**
   - Per assignment rules, tests requiring authorized credentials (`TC016`–`TC018`, `TC101`, `TC103`, `TC105`, `TC107`, `TC108`) or unavailable packages (`TC104` Chrome extension) cannot be executed without credentials, so marking them `Blocked` with a clear reason is accurate and honest.
2. **What real defects did you find?**
   - `/coming-soon/college` and `/coming-soon/company` return `404` (`BUG001`, `BUG002`); clicking `Sign Up` on Home does not open a registration form (`BUG003`); `axe-core` flagged accessibility violations across all 3 browsers (`TC024`); and cold page load exceeded `4000ms` in Chromium/Firefox (`TC030`).
3. **What framework issues did you fix?**
   - Filtered `blob:` URLs out of `api_endpoints` in `conftest.py` so `requests` doesn't crash with `InvalidSchema` on WebKit, and updated `submit()` in `helpers.py` to target visible modal submit buttons and check `is_enabled()` before clicking.
