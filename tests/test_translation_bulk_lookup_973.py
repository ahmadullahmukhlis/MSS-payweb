import pytest
from pyweb.localization import Translator

def test_bulk_lookup(tmp_path):
    (tmp_path/"en.json").write_text('{"hello":"Hello :name","bye":"Bye"}')
    (tmp_path/"ps.json").write_text('{"bye":"goodbye"}')
    t=Translator(tmp_path)
    assert t.get_many(["bye","hello","missing"],locale="ps",name="Ali")=={"bye":"goodbye","hello":"Hello Ali","missing":"missing"}
    with pytest.raises(ValueError):t.get_many(["hello","hello"])
    with pytest.raises(ValueError):t.get_many("hello")
