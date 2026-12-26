"""Browser regression for bounded, editable repeater records."""
import sys
from playwright.sync_api import sync_playwright, expect


def main(url):
    with sync_playwright() as p:
        browser = p.chromium.launch()
        try:
            page = browser.new_page()
            page.goto(url)
            page.evaluate("""async () => {
                await import('/mss-ui.js');
                document.body.replaceChildren();
                const form=document.createElement('mss-form');
                form.fields=[{name:'items',label:'Items',type:'repeater',
                    required:true,minRows:1,maxRows:3,reorderable:true,duplicatable:true,
                    uniqueBy:'sku',fields:[{name:'sku',label:'SKU',required:true},
                    {name:'note',label:'Note',type:'textarea'},
                    {name:'qty',label:'Quantity',type:'number',min:1,step:1}],
                    defaultValue:[{sku:'A',note:'first',qty:1,secret:'omit'}]}];
                form.addEventListener('mss-submit', e=>window.payload=e.detail);
                document.body.append(form);
            }""")
            form = page.locator("mss-form")
            expect(form.get_by_role("button",name="Remove row")).to_be_disabled()
            form.get_by_role("button",name="Duplicate row").click()
            expect(form.get_by_text("2 / 3 records · Duplicate record value")).to_be_visible()
            form.get_by_label("SKU",exact=True).nth(1).fill("B")
            form.get_by_label("Note",exact=True).nth(1).fill("second")
            form.get_by_role("button",name="Move up").nth(1).click()
            expect(form.get_by_label("SKU",exact=True).first).to_have_value("B")
            form.get_by_role("button",name="Save",exact=True).click()
            page.wait_for_function("window.payload !== undefined")
            assert page.evaluate("window.payload.items") == [
                {"sku":"B","note":"second","qty":1},
                {"sku":"A","note":"first","qty":1}]
            form.get_by_role("button",name="Add row").click()
            expect(form.get_by_role("button",name="Add row")).to_be_disabled()
            form.get_by_role("button",name="Reset",exact=True).click()
            expect(form.get_by_label("SKU",exact=True)).to_have_count(1)
            expect(form.get_by_label("SKU",exact=True)).to_have_value("A")
        finally:
            browser.close()


if __name__ == "__main__":
    main(sys.argv[1])
