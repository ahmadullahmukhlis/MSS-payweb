"""Run against a generated starter with teams enabled; credentials are supplied via environment."""
import os
import sys
from playwright.sync_api import sync_playwright, expect

def main(url):
    with sync_playwright() as playwright:
        browser=playwright.chromium.launch()
        try:
            page=browser.new_page()
            page.goto(url)
            page.locator("input[name=email]").fill(os.environ["MSS_TEST_EMAIL"])
            page.locator("input[name=password]").fill(os.environ["MSS_TEST_PASSWORD"])
            page.locator("mss-form button[type=submit]").click()
            expect(page.get_by_role("heading",name="Dashboard",exact=True)).to_be_visible()
            page.evaluate("location.hash='#/settings'")
            expect(page.get_by_role("heading",name="Settings",exact=True)).to_be_visible()
            expect(page.locator(".mss-settings-page")).to_be_visible()
            expect(page.locator("dialog[open]")).to_have_count(0)
            page.reload()
            expect(page.get_by_role("heading",name="Settings",exact=True)).to_be_visible()
            page.evaluate("location.hash='#/teams'")
            expect(page.get_by_role("heading",name="Teams",exact=True)).to_be_visible()
            expect(page.get_by_role("heading",name="Team records")).to_be_visible()
            expect(page.locator(".mss-team-page table").first).to_be_visible()
            expect(page.locator("dialog[open]")).to_have_count(0)
            page.get_by_role("button",name="Create team",exact=True).click()
            expect(page.locator("dialog[open] mss-form")).to_be_visible()
            page.get_by_role("button",name="Cancel",exact=True).click()
            expect(page.locator("dialog[open]")).to_have_count(0)
        finally:
            browser.close()

if __name__=="__main__":
    main(sys.argv[1])
