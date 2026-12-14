"""Run against a freshly started container after installing Playwright."""
import json
from playwright.sync_api import sync_playwright

with sync_playwright() as playwright:
    browser = playwright.chromium.launch()
    page = browser.new_page()
    page.goto("http://127.0.0.1:8080/")
    page.locator("button").click()
    page.locator("li").wait_for(timeout=5000)
    assert "HTTP 200" in page.locator("li").inner_text()
    assert "error" not in json.loads(page.locator("pre").inner_text())
    for width in (1280, 375):
        page.set_viewport_size({"width": width, "height": 800})
        assert page.evaluate("document.documentElement.scrollWidth <= innerWidth")
    browser.close()
