import pytest
from pyweb import frontend_asset_preload as m
MAN={"app":{"file":"a.js","imports":["dep"],"css":["a.css"]},"dep":{"file":"b.js","css":["b.css"]}}

def test_tags():
    value=m.render_entry(MAN,"app")
    assert "modulepreload" in value and "/build/b.js" in value and "/build/a.css" in value
    assert value.count("script type")==1

def test_link():
    assert "as=style" in m.link_header(MAN,"app")
    with pytest.raises(ValueError): m.link_header(MAN,"app",maximum=1)

def test_path():
    with pytest.raises(ValueError): m.asset_url("/build","../secret")
    assert m.asset_url("/build","a b.js")=="/build/a%20b.js"
