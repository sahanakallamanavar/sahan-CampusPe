"""One-command runner: crawl -> tests (multi-browser) -> Excel/MD reports."""
import argparse, subprocess, sys

ap = argparse.ArgumentParser()
ap.add_argument("--browsers", nargs="+", default=["chromium"],
                help="e.g. --browsers chromium firefox webkit")
ap.add_argument("--skip-crawl", action="store_true")
args = ap.parse_args()

py = sys.executable
if not args.skip_crawl:
    subprocess.run([py, "tools/crawl.py"])
cmd = [py, "-m", "pytest"]
for b in args.browsers:
    cmd += ["--browser", b]
subprocess.run(cmd)                      # failures are findings, not errors
subprocess.run([py, "tools/make_reports.py"])
print("\nDone. See CampusPe_QA_Report.xlsx, QA_Summary.md, reports/ and evidence/")
