"""Verify opt-in record details, nested tabs, drawer and below-table behavior."""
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
                await import('/mss-api.js');
                document.body.replaceChildren();
                const rows = [{id:1,name:'Example',profile:{city:'Kabul'},history:[{action:'Created'}],password_hash:'hidden-test'}];
                for(const tag of ['mss-table','mss-remote-table']){
                    const table=document.createElement(tag);
                    table.columns=[{key:'name',label:'Name'}];
                    if(tag==='mss-table')table.rows=rows;
                    else table.source=async()=>({data:rows,total:1});
                    document.body.append(table);
                }
            }""")
            for tag in ("mss-table", "mss-remote-table"):
                table = page.locator(tag)
                expect(table.get_by_text("Example", exact=True)).to_be_visible()
                expect(table.locator(".mss-detail-row")).to_have_count(0)
                table.get_by_text("Example", exact=True).click()
                expect(table.locator(".mss-record-details")).to_have_count(0)
                table.evaluate("(t)=>t.config={showDetails:true,detailMode:'below',detailTabLabels:{history:'Activity'}}")
                table.get_by_text("Example", exact=True).click()
                expect(table.locator(".mss-detail-trigger")).to_have_count(0)
                panel = table.locator(".mss-record-below")
                expect(panel).to_be_visible()
                expect(panel.get_by_text("hidden-test")).to_have_count(0)
                panel.get_by_role("tab", name="Profile").click()
                expect(panel.get_by_text("Kabul", exact=True)).to_be_visible()
                panel.get_by_role("tab", name="Activity (1)").click()
                expect(panel.get_by_text("Created", exact=True)).to_be_visible()
                panel.get_by_role("button", name="Close details").click()
                expect(panel).to_have_count(0)
                table.evaluate("(t)=>t.detailMode='sidebar'")
                row = table.locator("tr.mss-detail-row")
                row.focus()
                row.press("Enter")
                expect(table.locator("dialog[open]")).to_be_visible()
                page.keyboard.press("Escape")
                expect(table.locator("dialog[open]")).to_have_count(0)
                table.evaluate("(t)=>t.showDetails=false")
                expect(table.locator(".mss-detail-row")).to_have_count(0)
                table.get_by_text("Example", exact=True).click()
                expect(table.locator(".mss-record-details")).to_have_count(0)
        finally:
            browser.close()


if __name__ == "__main__":
    main(sys.argv[1])
