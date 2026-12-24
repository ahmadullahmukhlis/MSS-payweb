"""Browser geometry contract for the shared Gateway-derived frontend."""
import sys
from playwright.sync_api import sync_playwright, expect


def main(url):
    with sync_playwright() as p:
        browser = p.chromium.launch()
        try:
            page = browser.new_page(viewport={"width": 1440, "height": 900})
            page.route("**/api/auth/login", lambda r: r.fulfill(json={"access_token": "layout-test"}))
            page.route("**/api/auth/me", lambda r: r.fulfill(json={"id": 1, "email": "layout@example.test"}))
            page.route("**/api/auth/logout", lambda r: r.fulfill(json={"ok": True}))
            page.goto(url)
            workspace = page.locator("mss-workspace")
            expect(workspace.get_by_role("heading", name="Sign in to your account")).to_be_visible()
            panel = workspace.locator(".mss-auth .mss-panel")
            assert abs(panel.bounding_box()["width"] - 440) <= 1
            email = workspace.get_by_label("Email address", exact=True)
            assert abs(email.bounding_box()["height"] - 44) <= 1
            workspace.get_by_role("button", name="Create an account").click()
            expect(workspace.get_by_role("heading", name="Create your account")).to_be_visible()
            assert abs(panel.bounding_box()["width"] - 440) <= 1
            workspace.get_by_role("button", name="Back to sign in").click()
            email.fill("layout@example.test")
            workspace.get_by_label("Password", exact=True).fill("example-password")
            workspace.get_by_role("button", name="Sign in", exact=True).click()
            topbar = workspace.locator(".mss-topbar")
            expect(topbar).to_be_visible()
            assert abs(topbar.bounding_box()["height"] - 48) <= 1
            sidebar = workspace.locator(".mss-dashboard .mss-brand")
            assert abs(sidebar.bounding_box()["width"] - 216) <= 1
            refresh = workspace.get_by_role("button", name="Refresh API connection")
            theme = workspace.get_by_role("button", name="Switch theme")
            profile = workspace.locator(".mss-profile summary")
            boxes = [item.bounding_box() for item in (refresh, theme, profile)]
            assert boxes[0]["x"] < boxes[1]["x"] < boxes[2]["x"]
            centers = [box["y"] + box["height"] / 2 for box in boxes]
            assert max(centers) - min(centers) <= 2
            nav = workspace.get_by_role("navigation", name="Main navigation")
            item = nav.get_by_role("button", name="Dashboard")
            assert item.bounding_box()["y"] - sidebar.bounding_box()["y"] < 90
            edge = workspace.get_by_role("button", name="Toggle sidebar", exact=True)
            bar = topbar.bounding_box()
            arrow = edge.bounding_box()
            assert abs(arrow["y"] + arrow["height"]/2 - (bar["y"] + bar["height"]/2)) <= 2
            assert abs(arrow["x"] + arrow["width"]/2 - (sidebar.bounding_box()["x"] + sidebar.bounding_box()["width"])) <= 2
            expect(workspace.locator(".mss-desktop-toggle")).to_have_count(0)
            expect(workspace.locator(".mss-mobile-toggle")).not_to_be_visible()
            theme.click()
            expect(workspace.locator(".mss-dashboard")).to_have_class(__import__("re").compile("mss-dark"))
            assert edge.evaluate("(e)=>getComputedStyle(e).backgroundColor") == "rgb(34, 46, 64)"
            theme.click()
            edge.click()
            expect(workspace.locator(".mss-dashboard")).to_have_class(__import__("re").compile("mss-collapsed"))
            page.wait_for_function("Math.abs(document.querySelector('.mss-brand').getBoundingClientRect().width-56)<1")
            edge.click()
            page.wait_for_function("Math.abs(document.querySelector('.mss-brand').getBoundingClientRect().width-216)<1")
            page.set_viewport_size({"width": 390, "height": 844})
            toggle = workspace.get_by_role("button", name="Open navigation")
            expect(toggle).to_be_visible()
            expect(edge).not_to_be_visible()
            toggle.click()
            expect(workspace.locator(".mss-dashboard")).to_have_class(__import__("re").compile("mss-drawer-open"))
            page.keyboard.press("Escape")
            expect(toggle).to_have_attribute("aria-expanded", "false")
            for width,height in [(320,568),(768,1024),(1024,768)]:
                page.set_viewport_size({"width":width,"height":height})
                expect(toggle).to_be_visible()
                toggle.click()
                expect(sidebar).to_be_visible()
                assert sidebar.bounding_box()["width"] <= width
                workspace.get_by_role("button",name="Close navigation drawer").click()
                expect(toggle).to_have_attribute("aria-expanded","false")
            page.set_viewport_size({"width":1440,"height":900})
            expect(edge).to_be_visible()
            profile.click()
            workspace.locator(".mss-profile-menu").get_by_role("button", name="Sign out").click()
            expect(workspace.get_by_role("heading", name="Sign in to your account")).to_be_visible()
        finally:
            browser.close()


if __name__ == "__main__":
    main(sys.argv[1])
