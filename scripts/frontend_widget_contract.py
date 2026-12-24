"""Exercise shared widget adapters against explicit test API contracts."""
import sys
import json
from playwright.sync_api import sync_playwright, expect


def main(url):
    with sync_playwright() as p:
        browser = p.chromium.launch()
        try:
            page = browser.new_page()
            writes = []

            def save(route):
                request = route.request
                assert request.method == "PUT"
                assert request.headers.get("authorization") == "Bearer widget-token"
                writes.append(request.post_data_json)
                route.fulfill(status=200, content_type="application/json", body="{}")

            page.route("**/api/widget-contract/1", save)
            page.goto(url)
            page.evaluate("""async () => {
              const {bindWidgetPersistence,bindFilePreviewUpload} = await import('/core/widget-persistence.js');
              const root=document.createElement('section');root.id='widget-contract';document.body.append(root);
              const cases=[
                ['mss-date-range','mss-range','range',{from:'2026-01-01',to:'2026-01-31'}],
                ['mss-reorder','mss-reorder','order',[{id:2},{id:1}]],
                ['mss-rich-editor','mss-rich-change','description','<p>Hello</p><script>bad()</script>']
              ];
              for(const [tag,event,field,value] of cases){
                const widget=document.createElement(tag),button=document.createElement('button'),status=document.createElement('p');
                button.id='save-'+field;status.id='status-'+field;button.textContent='Save '+field;
                root.append(widget,button,status);
                bindWidgetPersistence(widget,{path:'/api/widget-contract',recordId:1,field,getToken:()=> 'widget-token',saveButton:button,status});
                widget.dispatchEvent(new CustomEvent(event,{detail:value}));
              }
              const file=document.createElement('mss-file-preview'),button=document.createElement('button'),status=document.createElement('p');
              button.id='save-file';status.id='status-file';root.append(file,button,status);
              bindFilePreviewUpload(file,{path:'/api/widget-upload',getToken:()=> 'widget-token',saveButton:button,status});
              file.dispatchEvent(new CustomEvent('mss-files',{detail:[new File(['hello'],'example.txt',{type:'text/plain'})]}));
            }""")
            uploads = []

            def upload(route):
                request = route.request
                assert request.method == "POST"
                assert request.headers.get("authorization") == "Bearer widget-token"
                assert "multipart/form-data" in request.headers.get("content-type", "")
                assert b"example.txt" in request.post_data_buffer
                assert b"hello" in request.post_data_buffer
                uploads.append(True)
                route.fulfill(status=201, content_type="application/json", body=json.dumps({"ok": True}))

            page.route("**/api/widget-upload", upload)
            for field in ("range", "order", "description"):
                page.locator("#save-" + field).click()
                expect(page.locator("#status-" + field)).to_have_text("Saved")
                expect(page.locator("#save-" + field)).to_be_disabled()
            assert writes == [
                {"range": {"from": "2026-01-01", "to": "2026-01-31"}},
                {"order": [{"id": 2}, {"id": 1}]},
                {"description": "<p>Hello</p>"},
            ]
            page.locator("#save-file").click()
            expect(page.locator("#status-file")).to_have_text("Upload completed")
            assert uploads == [True]
        finally:
            browser.close()


if __name__ == "__main__":
    main(sys.argv[1])
