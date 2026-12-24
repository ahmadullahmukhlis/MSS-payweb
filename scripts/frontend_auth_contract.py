"""Run against a served generated frontend: python scripts/frontend_auth_contract.py URL."""
import sys
from playwright.sync_api import sync_playwright


def main(url):
    with sync_playwright() as p:
        browser = p.chromium.launch()
        page = browser.new_page()
        page.goto(url)
        result = page.evaluate("""async () => {
          const {authenticate} = await import('/core/controllers/auth-controller.js');
          const original = window.fetch;
          let payload, profile, calls;
          window.fetch = async (url, options) => {
            calls.push({path: new URL(url).pathname, token: options.headers.get('Authorization')});
            return new Response(JSON.stringify(calls.length === 1 ? payload : profile),
              {status: 200, headers: {'Content-Type': 'application/json'}});
          };
          try {
            for (const invalid of [null, {}, {access_token: ''}, {access_token: 123}, {access_token: 'a b'}]) {
              payload = invalid; calls = [];
              let rejected = false;
              try { await authenticate('login', {}); } catch { rejected = true; }
              if (!rejected || calls.length !== 1) throw Error('Invalid token accepted');
            }
            payload = {access_token: 'test-token'};
            for (const invalid of [null, [], 'user']) {
              profile = invalid; calls = [];
              let rejected = false;
              try { await authenticate('login', {}); } catch { rejected = true; }
              if (!rejected || calls.length !== 2) throw Error('Invalid user accepted');
            }
            profile = {id: 1}; calls = [];
            const session = await authenticate('login', {});
            if (session.token !== 'test-token' || session.user.id !== 1 ||
                calls[1].token !== 'Bearer test-token') throw Error('Valid session failed');
            return true;
          } finally { window.fetch = original; }
        }""")
        assert result is True
        from playwright.sync_api import expect
        page.route("**/api/auth/login", lambda r: r.fulfill(json={"access_token":"refresh-test"}))
        page.route("**/api/auth/me", lambda r: r.fulfill(json={"id":1,"email":"refresh@example.test"}))
        page.route("**/api/auth/logout", lambda r: r.fulfill(status=204))
        page.reload()
        workspace=page.locator("mss-workspace")
        workspace.get_by_label("Email address",exact=True).fill("refresh@example.test")
        workspace.get_by_label("Password",exact=True).fill("example-password")
        workspace.get_by_role("button",name="Sign in",exact=True).click()
        expect(workspace.locator(".mss-dashboard")).to_be_visible()
        page.reload()
        expect(workspace.locator(".mss-dashboard")).to_be_visible()
        page.unroute("**/api/auth/me")
        page.route("**/api/auth/me",lambda r:r.fulfill(status=401,json={"detail":"Expired"}))
        page.reload()
        expect(workspace.get_by_role("heading",name="Sign in to your account")).to_be_visible()
        assert page.evaluate("sessionStorage.getItem('mss.auth.session.v1')") is None
        browser.close()


if __name__ == '__main__':
    main(sys.argv[1])
