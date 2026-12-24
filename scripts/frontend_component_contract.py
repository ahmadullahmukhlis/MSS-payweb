"""Browser contract checks for generated shared UI; run against a served starter."""
import sys
from playwright.sync_api import sync_playwright, expect

def main(url):
    with sync_playwright() as p:
        browser=p.chromium.launch()
        page=browser.new_page(viewport={"width":1440,"height":900})
        page.goto(url)
        page.evaluate("""async () => {
          await import('/mss-ui.js');
          const form=document.createElement('mss-form');
          form.id='contract-form';form.dataset.density='xs';
          form.schema=[{key:'name',label:'Name',required:true},{key:'email',label:'Email',type:'email',required:true}];
          document.body.append(form);
        }""")
        form=page.locator('#contract-form')
        form.get_by_role('button',name='Save').click()
        expect(form.locator('[aria-invalid=true]')).to_have_count(2)
        name=form.get_by_label('Name')
        assert 23 <= name.bounding_box()['height'] <= 29
        name.fill('Product')
        expect(name).not_to_have_attribute('aria-invalid','true')
        page.evaluate("""() => document.querySelector('#contract-form').showErrors({name:['Already exists']})""")
        expect(form.get_by_text('Already exists')).to_be_visible()
        expect(name).to_have_value('Product')
        browser.close()
if __name__=='__main__':main(sys.argv[1])
