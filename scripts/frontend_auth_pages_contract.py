"""Browser contract for separate authentication pages."""
import sys
from playwright.sync_api import sync_playwright, expect


def main(url):
    with sync_playwright() as p:
        browser = p.chromium.launch()
        try:
            page = browser.new_page()
            page.route("**/api/auth/password/status", lambda route: route.fulfill(json={"enabled": True}))
            def login(route):
                if route.request.post_data_json.get("otp") == "123456":
                    route.fulfill(json={"access_token": "test-session"})
                else:
                    route.fulfill(status=401, json={"detail": {"code": "mfa_required", "message": "Verification required"}})
            page.route("**/api/auth/login", login)
            page.route("**/api/auth/me", lambda route: route.fulfill(json={"id": 1, "email": "tester@example.test"}))
            page.goto(url)
            workspace = page.locator("mss-workspace")
            expect(workspace.locator("input[name=otp]")).to_have_count(0)
            expect(workspace.locator("input[name=recovery_code]")).to_have_count(0)
            workspace.get_by_role("button", name="Toggle Password visibility", exact=True).click()
            expect(workspace.locator("input[name=password]")).to_have_attribute("type", "text")
            workspace.get_by_role("button", name="Toggle Password visibility", exact=True).click()
            workspace.get_by_role("button", name="Create an account").click()
            workspace.locator("input[name=email]").fill("tester@example.test")
            workspace.locator("input[name=password]").fill("a-long-password")
            workspace.locator("input[name=password_confirmation]").fill("another-password")
            workspace.locator("mss-form button[type=submit]").click()
            expect(workspace.get_by_text("Values do not match.")).to_be_visible()
            workspace.get_by_role("button", name="Back to sign in").click()
            workspace.locator("input[name=email]").fill("tester@example.test")
            workspace.locator("input[name=password]").fill("a-long-password")
            workspace.locator("mss-form button[type=submit]").click()
            expect(workspace.get_by_role("heading", name="Verify your identity")).to_be_visible()
            expect(workspace.locator("input[name=password]")).to_have_count(0)
            workspace.locator("input[name=otp]").fill("123456")
            workspace.locator("mss-form button[type=submit]").click()
            expect(workspace.locator(".mss-topbar")).to_be_visible()
        finally:
            browser.close()


if __name__ == "__main__":
    main(sys.argv[1])
