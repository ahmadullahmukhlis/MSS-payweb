"""Browser acceptance for field-addressed server errors in dynamic forms."""
import sys
from playwright.sync_api import sync_playwright,expect

def main(url):
    with sync_playwright() as p:
        browser=p.chromium.launch()
        try:
            page=browser.new_page()
            page.goto(url)
            page.evaluate("""async()=>{
                await import('/mss-ui.js');
                document.body.replaceChildren();
                const form=document.createElement('mss-form');
                form.fields=[{name:'customer.name',label:'Customer',type:'text'},
                    {name:'items',type:'repeater',minRows:1,maxRows:3,reorderable:true,
                    fields:[{name:'sku',label:'SKU'},{name:'qty',label:'Quantity',type:'number'}],
                    defaultValue:[{sku:'A',qty:1},{sku:'B',qty:2}]}];
                document.body.append(form);
                await new Promise(resolve=>setTimeout(resolve,0));
            }""")
            form=page.locator("mss-form")
            assert page.evaluate("""()=>document.querySelector('mss-form').applyServerErrors({detail:{errors:{
              'customer.name':['Required'],'items.0.sku':['Duplicate'],'items.1.qty':['Too low'],
              '_payload':['Please review'], 'unknown':['Unknown field']
            }}})""")
            expect(form.locator('[name="customer.name"]')).to_have_attribute("aria-invalid","true")
            expect(form.locator('[data-error-path="items.0.sku"]')).to_have_attribute("aria-invalid","true")
            expect(form.locator('[data-error-path="items.1.qty"]')).to_have_attribute("aria-invalid","true")
            expect(form.locator('[data-error-path="items.1.sku"]')).not_to_have_attribute("aria-invalid","true")
            expect(form.locator(".mss-form-error-summary")).to_contain_text("Please review")
            expect(form.locator(".mss-form-error-summary")).to_contain_text("Unknown field")
            assert page.evaluate("""()=>{const i=document.querySelector('[data-error-path="items.0.sku"]');
                return document.getElementById(i.getAttribute('aria-errormessage')).textContent==='Duplicate'}""")
            form.locator('[data-error-path="items.0.sku"]').fill("C")
            expect(form.locator('[data-error-path][aria-invalid=true]')).to_have_count(0)
            expect(form.locator(".mss-form-error-summary")).to_have_count(0)
            page.evaluate("""()=>document.querySelector('mss-form').showErrors({'items.1.qty':['<script>bad</script>']})""")
            expect(form.get_by_text("<script>bad</script>",exact=True)).to_be_visible()
            assert form.locator(".mss-field-error script").count()==0
            page.evaluate("""()=>document.querySelector('mss-form').clearErrors()""")
            expect(form.locator(".mss-field-error")).to_have_count(0)
            expect(form.locator("[aria-invalid=true]")).to_have_count(0)
        finally:
            browser.close()

if __name__=="__main__":main(sys.argv[1])
