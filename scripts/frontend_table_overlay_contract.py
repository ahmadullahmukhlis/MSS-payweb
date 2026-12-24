"""Run against a served starter to verify table overlays do not reflow content."""
import sys
from playwright.sync_api import sync_playwright, expect


def main(url):
    with sync_playwright() as p:
        browser = p.chromium.launch()
        try:
            page = browser.new_page(viewport={"width": 1440, "height": 900})
            page.route("**/api/auth/login", lambda r: r.fulfill(json={"access_token": "table-test"}))
            page.route("**/api/auth/me", lambda r: r.fulfill(json={"id": 1, "email": "table@example.test"}))
            page.goto(url)
            workspace = page.locator("mss-workspace")
            workspace.get_by_label("Email address", exact=True).fill("table@example.test")
            workspace.get_by_label("Password", exact=True).fill("example-password")
            workspace.get_by_role("button", name="Sign in", exact=True).click()
            table = workspace.locator("mss-table").first
            expect(table).to_be_visible()
            baseline = table.bounding_box()["height"]
            grid = table.locator("table")
            y = grid.bounding_box()["y"]
            table.get_by_role("button", name="Export", exact=True).click()
            expect(table.locator(".mss-dt-export-panel")).to_be_visible()
            assert abs(table.bounding_box()["height"] - baseline) <= 1
            assert abs(grid.bounding_box()["y"] - y) <= 1
            page.keyboard.press("Escape")
            expect(table.locator(".mss-dt-export-panel")).not_to_be_visible()
            table.get_by_role("button", name="Filters", exact=True).click()
            dialog = table.get_by_role("dialog", name="Table filters")
            expect(dialog).to_be_visible()
            assert abs(table.bounding_box()["height"] - baseline) <= 1
            assert abs(grid.bounding_box()["y"] - y) <= 1
            dialog.get_by_role("button", name="Close filters").click()
            expect(dialog).not_to_be_visible()
            table.get_by_role("button", name="Filters", exact=True).click()
            dialog.get_by_role("button", name="Apply filters").click()
            expect(dialog).not_to_be_visible()
            expect(table.get_by_label("Rows per page", exact=True)).to_be_visible()
        finally:
            browser.close()


if __name__ == "__main__":
    main(sys.argv[1])
