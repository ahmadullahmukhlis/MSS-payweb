import pytest
from pyweb.localization import Translator
from pyweb.localization_nested_import import decode_nested, import_catalog


def test_nested_namespace_and_unicode():
    raw='{"welcome":{"message":"سلام :name"},"items":{"one":"One","other":"Many"}}'.encode()
    assert decode_nested(raw,namespace="shop")=={
        "shop.welcome.message":"سلام :name","shop.items.one":"One","shop.items.other":"Many"}


@pytest.mark.parametrize("raw",[b'{"a":"x","a":"y"}',b'{"a.b":"x"}',b'{"a":[1]}',b'{"a":null}'])
def test_invalid(raw):
    with pytest.raises(ValueError):
        decode_nested(raw)


def test_budgets():
    with pytest.raises(ValueError):
        decode_nested(b'{"a":{"b":"x"}}',max_depth=1)
    with pytest.raises(ValueError):
        decode_nested(b'{"a":"x","b":"y"}',max_entries=1)


def test_atomic_import_and_cache(tmp_path):
    t=Translator(tmp_path)
    assert t.get("welcome.name",locale="ps")=="welcome.name"
    policy={"actor":"admin","authorize":lambda a,l:a=="admin" and l=="ps"}
    raw='{"welcome":{"name":"سلام :name"}}'.encode()
    assert import_catalog(t,"PS",raw,**policy)["entries"]==1
    assert t.get_strict("welcome.name",locale="ps",name="Ali")=="سلام Ali"
    with pytest.raises(FileExistsError):
        import_catalog(t,"ps",b'{"welcome":{"name":"new"}}',**policy)
    with pytest.raises(ValueError):
        import_catalog(t,"ps",b'{"welcome":1}',overwrite=True,**policy)
    assert t.get("welcome.name",locale="ps",name="Ali")=="سلام Ali"
    import_catalog(t,"ps",b'{"welcome":{"name":"new"}}',overwrite=True,**policy)
    assert t.get("welcome.name",locale="ps")=="new"


def test_denial(tmp_path):
    t=Translator(tmp_path)
    with pytest.raises(PermissionError):
        import_catalog(t,"ps",b'{"a":"x"}',actor=None,authorize=lambda *a:True)
    assert not (tmp_path/"ps.json").exists()
