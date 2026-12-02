"""Builds CampusPe_QA_Report.xlsx + QA_Summary.md from reports/results.json etc."""
import json, re, sys, pathlib, datetime, collections
ROOT = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from openpyxl import Workbook
from openpyxl.styles import Font, PatternFill, Alignment
from openpyxl.utils import get_column_letter
from config import BASE_URL, REPORTS

# ---------- seed test cases: (id, module, title, type, steps, expected) ----------
CASES = [
 ("TC001","Smoke","Home page loads","Smoke/Positive","Open base URL","200 OK, page has a title"),
 ("TC002","Smoke","No JS console errors on home","Functional","Open home, watch console","No console/page errors"),
 ("TC003","Integration","No failed network calls on home","Integration","Open home, watch network","No 4xx/5xx responses"),
 ("TC004","Security","HTTP redirects to HTTPS","Negative","Request http:// URL","Redirected to https://"),
 ("TC005","Regression","Internal links are not broken","Regression","Request each internal link","All return < 400"),
 ("TC006","Negative","Unknown URL handled gracefully","Negative/Edge","Open /nonexistent-page","Friendly 404, no stack trace"),
 ("TC010","Auth","Login entry point reachable","Smoke","Find login link on home","Login form reachable"),
 ("TC011","Auth","Empty login submit blocked","Negative","Submit empty login form","Validation shown; not logged in"),
 ("TC012","Auth","Invalid credentials rejected","Negative","Enter wrong email/password","Error shown; not logged in"),
 ("TC013","Auth","Over-long input handled","Boundary","300-char email, 1000-char password","No 5xx; not logged in"),
 ("TC014","Auth","Password field masked","Usability/Security","Inspect password input","type=password"),
 ("TC015","Security","Script payload not executed (non-destructive)","Negative/Security","Enter <script> payload in login","No dialog/script executed"),
 ("TC016","Auth","Valid login","Positive","Login with authorized account","Logged-in state reached"),
 ("TC017","Auth","Session ends when storage cleared","Session","Login, clear cookies/storage, reload","Logged out"),
 ("TC018","Auth","Logout works","Positive","Login then logout","Logged-out state"),
 ("TC019","Access control","Protected routes need auth","Negative/Access","Visit /dashboard,/profile,/admin unauthenticated","Redirect/deny"),
 ("TC020","UI/Responsive","No horizontal overflow at 4 viewports","Usability/Responsive","Resize to 375/768/1366/1920","No sideways scroll"),
 ("TC021","Accessibility","Images have alt text","Accessibility","Scan <img> tags","All have alt"),
 ("TC022","Accessibility","lang, viewport meta, h1 present","Accessibility","Inspect document","All present"),
 ("TC023","Accessibility","Keyboard Tab navigation works","Accessibility","Press Tab repeatedly","Focus moves to elements"),
 ("TC024","Accessibility","axe-core scan: no critical/serious issues","Accessibility","Run axe on home","0 critical/serious"),
 ("TC030","Performance","Page load within budget","Performance","Load home, read Navigation Timing","Load <= budget"),
 ("TC031","Performance","LCP <= 2.5s (Chromium)","Performance","Observe LCP","<= 2500 ms"),
 ("TC032","Performance","Page weight <= 5 MB","Performance","Sum transfer sizes","<= 5 MB"),
 ("TC040","API","Endpoints return valid status & JSON","API","GET discovered endpoints","No 5xx; JSON parses"),
 ("TC041","API","API response time within budget","API/Performance","Time each GET","<= budget"),
 ("TC042","API","OPTIONS/HEAD do not 5xx","API/Negative","Send OPTIONS and HEAD","No 5xx"),
 ("TC043","Security","Security headers present","Security","Inspect response headers","HSTS, nosniff, CSP/XFO"),
 ("TC044","API","Malformed query params handled","API/Negative","Send ?page=abc, ?limit=-1 ...","No 5xx; no stack trace"),
 ("TC045","API/Auth","Private endpoints enforce auth","API/Access","Compare anon vs token requests","Anon denied on private data"),
 ("TC046","API","GET responses consistent (data consistency)","API","Call same GET twice","Identical bodies"),
 ("TC050","CampusPe/Jobs","Jobs page loads and lists jobs","Smoke/Functional","Open /jobs","200 OK; Job Search heading visible"),
 ("TC051","CampusPe/Jobs","Job search & filter by location/type","Functional","Filter by Location and Full-Time","No 5xx errors; UI responds"),
 ("TC052","CampusPe/Nav","Navigation from Home to Jobs","Functional","Click Jobs in header","Navigates to /jobs"),
 ("TC053","CampusPe/Auth","Sign Up modal opens","Functional","Click Sign Up on home","Registration form opens"),
 ("TC054","CampusPe/Auth","Login modal has Google SSO & Forgot password","Functional/UX","Open Sign In modal","Google SSO and Forgot password present"),
 ("TC055","CampusPe/Responsive","Jobs page mobile responsive (375px)","UI/Responsive","Resize /jobs to 375x812","No horizontal overflow"),
 # ---- manual-only cases (cannot / should not be automated safely) ----
 ("TC100","E2E","Student registration with synthetic data","End-to-end (manual)","Register using synthetic details","Account created; verification works"),
 ("TC101","E2E","Profile creation/edit with field boundaries","Boundary (manual)","Edit profile, test min/max/special chars","Validations correct"),
 ("TC102","E2E","Job search & filters (NO real application)","Functional (manual)","Search/filter jobs; stop before Apply","Relevant results; filters work"),
 ("TC103","AI","AI recommendation accuracy/relevance","Exploratory (manual)","Vary profile skills; compare recs","Recommendations match profile"),
 ("TC104","Extension","Chrome extension (if available/authorized)","Compatibility (manual)","Install & exercise extension","Works or mark Blocked"),
 ("TC105","Roles","Role/permission matrix (student/recruiter/admin)","Access control (manual)","Try each role's pages/actions","Each role sees only allowed items"),
 ("TC106","Compatibility","Real-device & cross-browser visual check","Compatibility (manual)","Check Chrome/Firefox/Safari/Android/iOS","Consistent layout"),
 ("TC107","Functional","Resume upload: valid/invalid/oversize types","Negative/Boundary (manual)","Upload pdf, exe, 20MB file","Valid accepted; invalid rejected"),
 ("TC108","Auth","Password reset / forgot password flow","Functional (manual)","Request reset with synthetic account","Secure, expiring link"),
]

PLAN = [
 ("Objective","Independently evaluate the CampusPe pre-production platform (jobs, internships, colleges, employers): find defects, validate functionality, recommend quality/reliability/UX improvements."),
 ("Scope (in)",f"{BASE_URL} only. Home landing page, /jobs live feed & search/filters, modal-based Sign In (email/password + Google SSO) & Sign Up, navigation (Colleges/Employers/Jobs), UI/UX, accessibility, responsive & cross-browser, API behaviour, light performance, basic non-destructive security checks."),
 ("Out of scope","Production, destructive tests, intrusive scans, load/stress, unauthorized access, real job applications (stop before Apply). Unavailable/unauthenticated features are marked Blocked with reason."),
 ("Approach","Risk-based: critical paths first (smoke -> modal auth -> /jobs search & filter -> API). Mix of automated checks (Playwright/pytest/requests) and manual exploratory testing."),
 ("Test types","Smoke, functional, exploratory, integration, regression, usability, accessibility, compatibility, API, auth/access control, performance (light), security (non-destructive)."),
 ("Environment","Pre-prod URL above; Chromium/Firefox/WebKit via Playwright; viewports 375/768/1366/1920; synthetic data; authorized accounts only."),
 ("Entry criteria","Environment reachable; authorized test accounts provided in .env (otherwise post-login tests Blocked)."),
 ("Exit criteria","All planned cases executed or Blocked-with-reason; defects documented with evidence; QA summary delivered."),
 ("Risks","No authorized student/recruiter/admin credentials supplied in .env (blocks TC016-TC018, TC100-TC108 post-login); /coming-soon/* routes return 404 and /explore/* return 403; Google SSO cannot be automated safely."),
 ("Tools","Python, pytest, pytest-playwright, requests, openpyxl, axe-core, Postman (API collection)."),
 ("Deliverables","CampusPe_QA_Report.xlsx, QA_Summary.md (+PDF), API_Report.md + Postman collection, UI_UX_Findings.md, automation/ + evidence/."),
]

SEV = {"Security": "High", "Auth": "High", "Access control": "High", "Smoke": "High", "API": "Medium",
       "Integration": "Medium", "Regression": "Medium", "Negative": "Medium", "Performance": "Medium",
       "Accessibility": "Medium", "UI/Responsive": "Medium"}

HDR_FILL = PatternFill("solid", fgColor="1F4E78")
COLORS = {"Pass": "C6EFCE", "Fail": "FFC7CE", "Blocked": "FFEB9C"}


def load(name, default):
    p = REPORTS / name
    return json.loads(p.read_text()) if p.exists() else default


def sheet(wb, title, header, rows, widths=None):
    ws = wb.create_sheet(title)
    ws.append(header)
    for c in ws[1]:
        c.font = Font(bold=True, color="FFFFFF"); c.fill = HDR_FILL
        c.alignment = Alignment(vertical="center", wrap_text=True)
    for r in rows:
        ws.append(list(r))
    for row in ws.iter_rows(min_row=2):
        for c in row:
            c.alignment = Alignment(wrap_text=True, vertical="top")
            if isinstance(c.value, str) and c.value in COLORS:
                c.fill = PatternFill("solid", fgColor=COLORS[c.value])
    for i, h in enumerate(header, 1):
        w = (widths or {}).get(h, 22)
        ws.column_dimensions[get_column_letter(i)].width = w
    ws.freeze_panes = "A2"
    return ws


def main():
    results = load("results.json", [])
    by_id = collections.defaultdict(list)
    for r in results:
        m = re.search(r"test_tc(\d+)", r["test"])
        if m:
            by_id["TC" + m.group(1)].append(r)
    automated = set()
    for f in (ROOT / "tests").glob("test_*.py"):
        automated |= {"TC" + n for n in re.findall(r"def test_tc(\d+)", f.read_text())}

    def browser_of(nodeid):
        m = re.search(r"(chromium|firefox|webkit)", nodeid.split("::")[-1])
        return m.group(1) if m else "-"

    def status_for(tc):
        rs = by_id.get(tc)
        if not rs:
            return "Not Executed"
        st = {r["status"] for r in rs}
        if "Fail" in st: return "Fail"
        if st == {"Blocked"}: return "Blocked"
        return "Pass"

    wb = Workbook(); wb.remove(wb.active)
    sheet(wb, "Test Plan", ["Section", "Details"], PLAN, {"Section": 20, "Details": 120})

    case_rows = []
    for tc, mod, title, typ, steps, exp in CASES:
        rs = by_id.get(tc, [])
        notes = "; ".join(f"{browser_of(r['test'])}: {r['status']}" + (f" ({r['detail'][:80]})" if r['status'] == 'Blocked' and r['detail'] else "") for r in rs)
        case_rows.append((tc, mod, title, typ, steps, exp,
                          "Yes" if tc in automated else "No (manual)", status_for(tc), notes))
    sheet(wb, "Test Cases", ["ID", "Module", "Title", "Type", "Steps", "Expected", "Automated", "Status", "Notes"],
          case_rows, {"Title": 40, "Steps": 40, "Expected": 34, "Notes": 50})

    sheet(wb, "Execution Results", ["Test (pytest node)", "Browser", "Status", "Duration (s)", "Detail"],
          [(r["test"], browser_of(r["test"]), r["status"], r["duration_s"], r["detail"][:600]) for r in results],
          {"Test (pytest node)": 60, "Detail": 90})

    # ---- bug report drafts from failures ----
    bugs, n = [], 1
    mod_of = {c[0]: c for c in CASES}
    ev_root = ROOT / "evidence"
    for r in results:
        if r["status"] != "Fail":
            continue
        m = re.search(r"test_tc(\d+)", r["test"])
        tc = "TC" + m.group(1) if m else "-"
        case = mod_of.get(tc, ("", "General", r["test"], "", "", ""))
        br = browser_of(r["test"])
        slug = m.group(0).replace("_", "-") if m else ""
        files = []
        if ev_root.exists() and slug:
            for d in ev_root.iterdir():
                if d.is_dir() and slug in d.name and (br == "-" or br in d.name):
                    files += [str(f.relative_to(ROOT)) for f in d.iterdir()]
        last = [l for l in r["detail"].splitlines() if l.strip().startswith(("E ", "AssertionError"))]
        actual = " ".join(l.strip() for l in last[:3]) or r["detail"][-300:]
        bugs.append((f"BUG-{n:03d}", f"[{case[1]}] {case[2]} failed ({br})", tc, case[4], case[5], actual,
                     SEV.get(case[1], "Medium"), "P2 (suggested - set after triage)",
                     "<describe user impact>", "\n".join(files) or "see reports/report.html", br, "Open"))
        n += 1
    sheet(wb, "Bug Report", ["Bug ID", "Title", "Test Case", "Steps to Reproduce", "Expected", "Actual",
                             "Severity (suggested)", "Priority", "User Impact", "Evidence", "Browser", "Status"],
          bugs, {"Title": 45, "Steps to Reproduce": 40, "Expected": 30, "Actual": 60, "Evidence": 45, "User Impact": 30})

    sm = load("site_map.json", [])
    sheet(wb, "Site Map", ["URL", "Status", "Title", "H1", "Forms", "Inputs", "Buttons"],
          [(s["url"], s.get("status"), s.get("title", s.get("error", "")), ", ".join(s.get("h1", [])),
            s.get("forms"), s.get("inputs"), ", ".join(s.get("buttons", []))) for s in sm], {"URL": 60, "Title": 40, "Buttons": 40})
    api = load("api_endpoints.json", {})
    sheet(wb, "API Endpoints", ["Endpoint (GET, discovered)", "Status seen in browser"], list(api.items()), {"Endpoint (GET, discovered)": 100})
    wb.save(ROOT / "CampusPe_QA_Report.xlsx")

    # ---- summary markdown ----
    c = collections.Counter(status_for(x[0]) for x in CASES)
    fails = [b for b in bugs]
    md = [f"# CampusPe QA Summary\n", f"Environment: {BASE_URL}  |  Generated: {datetime.datetime.now():%Y-%m-%d %H:%M}\n",
          "## Execution overview\n",
          *(f"- {k}: {v}" for k, v in c.items()),
          "\n## Failed checks (candidate defects - verify manually before reporting)\n",
          *(f"- {b[0]}: {b[1]} -> {b[5][:150]}" for b in fails),
          "\n## Blocked items\n", "- (list each Blocked case and the reason, e.g. no authorized account / OTP login)\n",
          "## Critical issues\n", "- (fill in after manual triage)\n",
          "## Limitations\n", "- Automation uses generic locators; verify results manually. Non-destructive tests only.\n",
          "## Recommendations / release readiness\n", "- (fill in: go / no-go with reasons)\n"]
    (ROOT / "QA_Summary.md").write_text("\n".join(md))
    print("Wrote CampusPe_QA_Report.xlsx and QA_Summary.md")


if __name__ == "__main__":
    main()
