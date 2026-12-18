from pathlib import Path
from playwright.sync_api import sync_playwright

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "docs" / "screenshots"
OUT.mkdir(parents=True, exist_ok=True)
BASE = "http://127.0.0.1:8766"

with sync_playwright() as p:
    browser = p.chromium.launch()
    page = browser.new_page(viewport={"width": 1400, "height": 900})
    page.goto(BASE + "/index.html", wait_until="networkidle")
    page.wait_for_selector("#kpis .value")
    errors = []
    page.on("pageerror", lambda err: errors.append(str(err)))
    page.on("console", lambda msg: errors.append(msg.text) if msg.type == "error" else None)
    before = page.locator("#kpis .value").first.inner_text()
    page.screenshot(path=str(OUT / "executive.png"), full_page=True)
    page.select_option("#contact", "cellular")
    page.wait_for_timeout(400)
    after = page.locator("#kpis .value").first.inner_text()
    print("contacts before", before, "after cellular", after)
    print("console errors", errors)
    page.goto(BASE + "/drill.html", wait_until="networkidle")
    page.wait_for_selector("#eduChart")
    page.screenshot(path=str(OUT / "drill.png"), full_page=True)
    page.goto(BASE + "/details.html", wait_until="networkidle")
    page.wait_for_selector("#rows tr")
    page.screenshot(path=str(OUT / "details.png"), full_page=False)
    browser.close()
