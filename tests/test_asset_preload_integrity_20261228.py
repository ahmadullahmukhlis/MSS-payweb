import pytest
import base64
from pyweb import frontend_asset_preload as m
MAN={"app":{"file":"a.js","imports":["dep","alias"],"css":["a.css"]},"dep":{"file":"b.js"},"alias":{"file":"a.js"}}
DIGEST="sha256-"+base64.b64encode(bytes(32)).decode()

def test_unsafe_direct_tag_urls():
    for value in ("https://example.com/x","//example.com/x","/a\nb"):
        with pytest.raises(ValueError):m.script_tag(value)
    assert m.asset_url("/build","a b.js")=="/build/a%20b.js"

def test_nonce_validation():
    with pytest.raises(ValueError):m.entry_tags(MAN,"app",nonce='"bad')
    assert 'nonce="YWJj"' in m.render_entry(MAN,"app",nonce="YWJj")

def test_integrity_on_all_selected_assets():
    tags=m.render_entry(MAN,"app",integrity={p:DIGEST for p in ("a.js","b.js","a.css")},require_integrity=True)
    assert tags.count('integrity=')==3 and tags.count('crossorigin="anonymous"')==3

def test_integrity_policy_rejects_invalid_or_missing_values():
    for inventory in ({"a.js":DIGEST},{"a.js":"sha256-AAAA","b.js":DIGEST,"a.css":DIGEST}):
        with pytest.raises(ValueError):m.entry_tags(MAN,"app",integrity=inventory,require_integrity=True)

def test_alias_does_not_preload_main_twice():
    assert m.render_entry(MAN,"app").count('/build/a.js')==1
    assert '/build/a.js' not in m.link_header(MAN,"app")

def test_header_and_path_budgets():
    with pytest.raises(ValueError):m.link_header(MAN,"app",maximum=65537)
    with pytest.raises(ValueError):m.asset_url("/build","a"*4097)
