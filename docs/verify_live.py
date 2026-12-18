from playwright.sync_api import sync_playwright

URL = "https://bank-term-deposit-analytics.vercel.app/"

with sync_playwright() as p:
    browser = p.chromium.launch()
    page = browser.new_page(viewport={"width": 1400, "height": 900})
    errors = []
    page.on("pageerror", lambda err: errors.append(str(err)))
    page.on("console", lambda msg: errors.append(msg.text) if msg.type == "error" else None)
    page.goto(URL, wait_until="networkidle")
    page.wait_for_selector("#kpis .value")
    title = page.title()
    before = page.locator("#kpis .value").first.inner_text()
    page.select_option("#contact", "cellular")
    page.wait_for_timeout(500)
    after = page.locator("#kpis .value").first.inner_text()
    page.evaluate("() => toggleCross('job', 'student')")
    page.wait_for_timeout(400)
    crossed = page.locator("#kpis .value").first.inner_text()
    chip = page.locator("#chip").inner_text()
    print("title", title)
    print("before", before)
    print("cellular", after)
    print("student", crossed)
    print("chip", chip)
    print("errors", errors)
    browser.close()
