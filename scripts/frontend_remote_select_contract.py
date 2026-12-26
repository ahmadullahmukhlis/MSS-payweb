"""Browser regression for remote lookup endpoint integration."""
import sys
from playwright.sync_api import sync_playwright, expect


def main(url):
    with sync_playwright() as p:
        browser = p.chromium.launch()
        try:
            page = browser.new_page()
            requests = []
            def route(handler):
                from urllib.parse import urlparse, parse_qs
                query = parse_qs(urlparse(handler.request.url).query)
                requests.append((handler.request.url, handler.request.headers))
                if "/selected?" in handler.request.url:
                    items = [{"id": v, "label": "Selected "+v, "disabled": False}
                             for v in query.get("id", []) if v != "missing"]
                    handler.fulfill(json={"items": items})
                else:
                    handler.fulfill(json={"items": [
                        {"id": "a", "label": "Alpha", "disabled": False},
                        {"id": "b", "label": "Beta", "disabled": True}
                    ], "next_offset": None})
            page.route("**/api/options**", route)
            page.goto(url)
            page.evaluate("""async () => {
                await import('/mss-ui.js');
                document.body.replaceChildren();
                const form=document.createElement('mss-form');
                form.fields=[{name:'roles',label:'Roles',type:'server-multi-select',
                  lookupEndpoint:'/api/options',lookupToken:()=> 'test-token',
                  defaultValue:['saved'],maxItems:2}];
                form.addEventListener('mss-submit', e=>window.payload=e.detail);
                document.body.append(form);
            }""")
            select=page.locator("select[name=roles]")
            expect(select.locator("option[value=saved]")).to_have_text("Selected saved")
            expect(select.locator("option[value=b]")).to_be_disabled()
            select.select_option(["saved","a"])
            expect(select.locator("option[value=a]")).to_have_text("Selected a")
            page.get_by_role("button",name="Save",exact=True).click()
            page.wait_for_function("window.payload !== undefined")
            assert set(page.evaluate("window.payload.roles")) == {"saved","a"}
            assert requests and all(h.get("authorization")=="Bearer test-token" for _,h in requests)
            page.get_by_role("button",name="Reset",exact=True).click()
            expect(select).to_have_values(["saved"])
        finally:
            browser.close()


if __name__ == "__main__":
    main(sys.argv[1])
