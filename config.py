import os, pathlib
try:
    from dotenv import load_dotenv
    load_dotenv()
except ImportError:
    pass

BASE_URL = os.getenv("BASE_URL", "https://preprod-5927.campuspe.com").rstrip("/")
TEST_EMAIL = os.getenv("TEST_EMAIL", "")
TEST_PASSWORD = os.getenv("TEST_PASSWORD", "")
API_TOKEN = os.getenv("API_TOKEN", "")
LOAD_BUDGET_MS = int(os.getenv("LOAD_BUDGET_MS", "4000"))
API_BUDGET_MS = int(os.getenv("API_BUDGET_MS", "2000"))

ROOT = pathlib.Path(__file__).parent
REPORTS = ROOT / "reports"
REPORTS.mkdir(exist_ok=True)

VIEWPORTS = {
    "mobile": (375, 812),
    "tablet": (768, 1024),
    "laptop": (1366, 768),
    "desktop": (1920, 1080),
}
