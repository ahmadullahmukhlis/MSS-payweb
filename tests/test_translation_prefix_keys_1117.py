import pytest
from pyweb.localization import Translator

def test_catalog_key_listing_is_exact(tmp_path):
    (tmp_path/"en.json").write_text('{"app.title":"Title","app.menu":"Menu","other":"Other"}')
    (tmp_path/"ps.json").write_text('{"app.title":"Local"}')
    t=Translator(tmp_path)
    assert t.keys("en",prefix="app.")==["app.menu","app.title"]
    assert t.keys("ps")==["app.title"]
    assert t.keys("ps",prefix="other")==[]
    with pytest.raises(ValueError):t.keys("en",prefix=True)
