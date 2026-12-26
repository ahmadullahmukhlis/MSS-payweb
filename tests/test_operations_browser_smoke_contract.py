"""Static contract checks supplement, not replace, Chromium smoke execution."""
from html.parser import HTMLParser
from pathlib import Path
import ast
from pyweb.operations_ui import PAGE

class IDs(HTMLParser):
    def __init__(self):
        super().__init__()
        self.ids={}
    def handle_starttag(self,tag,attrs):
        attrs=dict(attrs)
        if "id" in attrs:
            assert attrs["id"] not in self.ids
            self.ids[attrs["id"]]=(tag,attrs)

def test_current_dashboard_smoke_selectors_exist():
    source=(Path(__file__).resolve().parents[1]/"scripts/browser_smoke.py").read_text()
    ids=IDs();ids.feed(PAGE)
    tree=ast.parse(source)
    selectors=[n.args[0].value for n in ast.walk(tree)
               if isinstance(n,ast.Call) and isinstance(n.func,ast.Attribute)
               and n.func.attr=="locator" and n.args and isinstance(n.args[0],ast.Constant)
               and isinstance(n.args[0].value,str) and n.args[0].value.startswith("#")]
    assert selectors
    assert all(s[1:] in ids.ids for s in selectors)

def test_status_region_and_password_input():
    ids=IDs();ids.feed(PAGE)
    assert ids.ids["notice"][1]["role"]=="status"
    assert ids.ids["notice"][1]["aria-live"]=="polite"
    assert ids.ids["token"][1]["type"]=="password"
    assert ids.ids["token"][1]["autocomplete"]=="off"

def test_token_edit_clears_stale_notice():
    assert "el('token').oninput=()=>{epoch++;controller?.abort();clearData();before=null;notice('');};" in PAGE
