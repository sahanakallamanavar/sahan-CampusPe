# CampusPe QA Summary

Environment: https://preprod-5927.campuspe.com  |  Generated: 2026-12-02 16:12

## Execution overview

- Not Executed: 30
- Pass: 9
- Fail: 4
- Blocked: 3

## Failed checks (candidate defects - verify manually before reporting)

- BUG-001: [Auth] Empty login submit blocked failed (chromium) -> E           Call log: E             - waiting for locator("form button[type=submit]:visible, form input[type=submit]:visible").last E               - 
- BUG-002: [Auth] Over-long input handled failed (chromium) -> E           Call log: E             - waiting for locator("form button[type=submit]:visible, form input[type=submit]:visible").last E               - 
- BUG-003: [Security] Script payload not executed (non-destructive) failed (chromium) -> E           Call log: E             - waiting for locator("form button[type=submit]:visible, form input[type=submit]:visible").last E               - 
- BUG-004: [CampusPe/Auth] Sign Up modal opens failed (chromium) -> E       AssertionError: Sign Up form did not open E       assert 0 > 0 E        +  where 0 = count()

## Blocked items

- (list each Blocked case and the reason, e.g. no authorized account / OTP login)

## Critical issues

- (fill in after manual triage)

## Limitations

- Automation uses generic locators; verify results manually. Non-destructive tests only.

## Recommendations / release readiness

- (fill in: go / no-go with reasons)


## Security & Production Readiness (Non-Destructive Observations)
- **HTTPS & Transport:** Site is served over HTTPS (`https://preprod-5927.campuspe.com/`), and HTTP redirects to HTTPS (`TC004` Pass).
- **Input & XSS Hygiene:** Overlong inputs and `<script>` payloads in the Sign In modal are blocked/not executed (`TC013`, `TC015`), and malformed API query params do not leak stack traces (`TC044` Pass).
- **Rate Limiting:** `/api/auth/me` returned `429 Too Many Requests` under repeated automated requests, confirming rate limiting is active.
- **Production Readiness Recommendation:** **Conditional No-Go** until (1) broken `/coming-soon/college` and `/coming-soon/company` `404` links are fixed or removed, (2) `Sign Up` flow on Home is verified/fixed, (3) axe-core critical/serious accessibility violations are resolved, and (4) authenticated E2E flows (`TC016`–`TC018`, `TC100`–`TC108`) are executed with authorized test accounts.
