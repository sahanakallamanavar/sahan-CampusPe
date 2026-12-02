# CampusPe QA Automation (Python + Playwright)

## Setup (Antigravity terminal: Terminal > New Terminal)
    python -m venv .venv
    # Windows:  .venv\Scripts\activate      macOS/Linux:  source .venv/bin/activate
    pip install -r requirements.txt
    playwright install
    cp .env.example .env      # then add authorized test account (optional)

## Run
    python run_all.py                                   # chromium only
    python run_all.py --browsers chromium firefox webkit
    pytest tests/test_02_auth.py --browser chromium     # a single module
    pytest --headed --slowmo 300                        # watch the browser (good for interview demo)

## Outputs
- CampusPe_QA_Report.xlsx  (Test Plan, Test Cases, Execution Results, Bug Report, Site Map, API Endpoints)
- QA_Summary.md            (fill in critical issues, limitations, recommendations)
- reports/report.html, reports/*.json, evidence/ (screenshots, videos, traces on failure)

## Rules honoured
Pre-prod only, synthetic data, GET/OPTIONS/HEAD for APIs, no load, no real applications, no destructive actions.
Tests needing credentials/token are reported as Blocked until supplied.
Open a trace: playwright show-trace evidence/<folder>/trace.zip
