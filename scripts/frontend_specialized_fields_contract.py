"""Browser regression for shared specialized dynamic form controls."""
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
                const form = document.createElement('mss-form');
                form.fields = [
                  {name:'items',label:'Items',type:'repeater',required:true,minRows:1,fields:[{name:'name',label:'Item name',required:true}]},
                  {name:'description',label:'Description',type:'rich-editor',required:true},
                  {name:'roles',label:'Roles',type:'server-multi-select',lookupSource:async()=>({data:[{value:'a',label:'Admin'},{value:'u',label:'User'}],total:2})},
                  {name:'attachment',label:'Attachment',type:'file-upload',accept:'.txt',maxBytes:1024},
                  {name:'avatar',label:'Avatar',type:'profile-image'}
                ];
                form.addEventListener('mss-submit', e=>{window.payload={...e.detail,attachment:e.detail.attachment.map(f=>f.name),avatar:e.detail.avatar.map(f=>f.name)};});
                document.body.append(form);
            }""")
            form = page.locator("mss-form")
            form.get_by_label("Item name", exact=True).fill("First")
            form.get_by_role("button", name="Add row").click()
            form.get_by_label("Item name", exact=True).nth(1).fill("Second")
            form.get_by_role("textbox", name="Rich text content").fill("Example content")
            expect(form.locator("select[name=roles] option")).to_have_count(2)
            form.locator("select[name=roles]").select_option(["a","u"])
            form.locator("input[name=attachment]").set_input_files({"name":"sample.txt","mimeType":"text/plain","buffer":b"sample"})
            form.get_by_role("button", name="Save", exact=True).click()
            page.wait_for_function("window.payload !== undefined")
            payload = page.evaluate("window.payload")
            assert payload["items"] == [{"name":"First"},{"name":"Second"}]
            assert "Example content" in payload["description"]
            assert payload["roles"] == ["a","u"]
            assert payload["attachment"] == ["sample.txt"]
            assert payload["avatar"] == []
        finally:
            browser.close()


if __name__ == "__main__":
    main(sys.argv[1])
