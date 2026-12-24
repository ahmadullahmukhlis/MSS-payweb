"""Verify schema aliases, conditional fields, confirmation and server validation."""
import sys
from playwright.sync_api import sync_playwright, expect


def main(url):
    with sync_playwright() as p:
        browser = p.chromium.launch()
        try:
            page = browser.new_page(viewport={"width": 1280, "height": 800})
            page.goto(url)
            page.evaluate("""async () => {
                await import('/mss-ui.js');
                document.body.replaceChildren();
                const form=document.createElement('mss-form');
                form.config={columns:2,appearance:'compact',submitLabel:'Create record',needConfirmation:true,hiddenFields:[{name:'source',value:'starter'}]};
                form.fields=[
                  {name:'name',label:'Name',required:true,defaultValue:'Example'},
                  {name:'enabled',label:'Enabled',type:'checkbox'},
                  {name:'notes',label:'Notes',type:'textarea',show:v=>v.enabled,required:true},
                  {name:'locked',label:'Locked',defaultValue:'Not submitted',disabledWhen:v=>v.enabled}
                ];
                form.addEventListener('mss-submit',e=>window.testSubmission=e.detail);
                document.body.append(form);
            }""")
            form = page.locator("mss-form")
            expect(form.locator("input[name=name]")).to_have_value("Example")
            expect(form.locator("textarea[name=notes]")).not_to_be_visible()
            form.locator("input[name=enabled]").check()
            expect(form.locator("textarea[name=notes]")).to_be_visible()
            expect(form.locator("input[name=locked]")).to_be_disabled()
            form.get_by_role("button", name="Create record").click()
            expect(form.locator("textarea[name=notes]")).to_have_attribute("aria-invalid", "true")
            form.locator("textarea[name=notes]").fill("Test note")
            form.evaluate("(f)=>f.applyServerErrors({fieldErrors:{name:'Already exists'}})")
            expect(form.get_by_text("Already exists")).to_be_visible()
            form.locator("input[name=name]").fill("Updated")
            expect(form.get_by_text("Already exists")).to_have_count(0)
            form.get_by_role("button", name="Create record").click()
            form.get_by_role("button", name="Confirm", exact=True).click()
            page.wait_for_function("window.testSubmission !== undefined")
            assert page.evaluate("window.testSubmission") == {"name":"Updated","enabled":True,"notes":"Test note","source":"starter"}
            page.set_viewport_size({"width":390,"height":844})
            assert form.locator(".dfb-root").evaluate("(e)=>getComputedStyle(e).gridTemplateColumns.split(' ').length") == 1
        finally:
            browser.close()


if __name__ == "__main__":
    main(sys.argv[1])
