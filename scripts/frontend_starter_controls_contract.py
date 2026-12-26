"""Run against an active MSS starter frontend: python script.py http://127.0.0.1:4200."""
import sys
from playwright.sync_api import sync_playwright, expect


def main(url):
    with sync_playwright() as playwright:
        browser = playwright.chromium.launch()
        try:
            page = browser.new_page()
            page.goto(url)
            page.evaluate("""async () => {
                await import('/components/starter-controls.js');
                await import('/mss-api.js');
                const host=document.createElement('section');
                host.id='starter-contract';
                for(const tag of ['mss-otp-input','mss-phone-input','mss-alert','mss-upload']){
                    const control=document.createElement(tag);
                    if(tag==='mss-alert'){control.setAttribute('dismissible','');control.setAttribute('message','Test notice');}
                    if(tag==='mss-upload'){control.setAttribute('accept','.txt');control.setAttribute('max-files','1');control.setAttribute('max-bytes','1024');}
                    host.append(control);
                }
                document.body.append(host);
            }""")
            host = page.locator("#starter-contract")
            otp = host.locator("mss-otp-input input")
            otp.fill("12a345")
            expect(otp).to_have_value("12345")
            phone = host.locator("mss-phone-input input")
            phone.fill("123")
            assert not phone.evaluate("(e)=>e.checkValidity()")
            phone.fill("+93700123456")
            assert phone.evaluate("(e)=>e.checkValidity()")
            host.get_by_role("button", name="Dismiss", exact=True).click()
            expect(host.locator("mss-alert")).to_be_hidden()
            upload = host.locator("mss-upload")
            start = upload.get_by_role("button", name="Upload", exact=True)
            expect(start).to_be_disabled()
            upload.locator("input[type=file]").set_input_files({"name":"sample.txt","mimeType":"text/plain","buffer":b"example"})
            expect(start).to_be_enabled()
            upload.get_by_role("button",name="Remove sample.txt").click()
            expect(start).to_be_disabled()
            upload.locator("input[type=file]").set_input_files({"name":"sample.bin","mimeType":"application/octet-stream","buffer":b"example"})
            expect(start).to_be_disabled()
            expect(upload.get_by_role("status")).to_contain_text("Rejected")
        finally:
            browser.close()


if __name__ == "__main__":
    main(sys.argv[1])
