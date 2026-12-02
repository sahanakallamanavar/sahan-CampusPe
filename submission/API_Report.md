# CampusPe Pre-Production API Report

**Scope:** Read-only (`GET`, `OPTIONS`, `HEAD`) validation of discovered XHR/fetch endpoints on `https://api-preprod.campuspe.com`.

## Discovered Endpoints & Results

| Endpoint | Method | Status Observed | Result | Notes |
| --- | --- | --- | --- | --- |
| `/api/jobs/live?country=india&sort=recommended&limit=20&offset=0` | GET | 200 | Pass | Returns valid JSON; response time within 2000ms budget; consistent across repeated GETs. |
| `/api/auth/me` | GET | 429 / 401 | Pass (Auth/Rate-limit) | Denies unauthenticated access; no 5xx error. Authenticated comparison blocked (no `API_TOKEN` in `.env`). |
| `/api/jobs/live` | OPTIONS / HEAD | < 500 | Pass | No 5xx server errors on preflight/HEAD requests. |

## Key Findings
1. **Rate Limiting Active:** `/api/auth/me` returned `429 Too Many Requests` during automated multi-browser runs, confirming rate limiting is enforced.
2. **Input Validation & Consistency:** Malformed query parameters (`?page=abc`, `?limit=-1`) did not trigger 5xx errors or stack-trace leakage.
3. **Framework Fix Applied:** Updated `conftest.py` to filter out `blob:` URLs captured in WebKit so `requests` only tests `http://` and `https://` endpoints.
4. **Blocked Coverage:** Authenticated API checks (`TC045` with `API_TOKEN`) are marked **Blocked** because no authorized bearer token was supplied.
