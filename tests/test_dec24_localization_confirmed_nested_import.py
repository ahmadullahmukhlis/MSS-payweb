import pytest
from pyweb.localization import Translator
from pyweb.localization_nested_import import (
    expand_catalog,flatten_catalog,preview_catalog_import,confirm_catalog_import,
)

def test_expand_roundtrip_and_collisions():
    rows={"welcome.name":"سلام :name","welcome.title":"Hello","empty":""}
    assert flatten_catalog(expand_catalog(rows))==rows
    for rows in ({"a":"x","a.b":"y"},{"a.b":"y","a":"x"},{"a..b":"x"}):
        with pytest.raises(ValueError):expand_catalog(rows)
    with pytest.raises(ValueError):expand_catalog({"a.b":"x"},max_depth=1)

def test_preview_confirm_and_cache_invalidation(tmp_path):
    path=tmp_path/"ps.json"
    path.write_text('{"old":"old","same":"old"}')
    t=Translator(tmp_path)
    assert t.get("same",locale="ps")=="old"
    raw=b'{"same":"new","added":"fresh"}'
    policy=dict(actor=1,authorize=lambda *a:True)
    plan=preview_catalog_import(t,"ps",raw,**policy)
    assert plan["added"]==("added",)
    assert plan["removed"]==("old",)
    assert plan["changed"]==("same",)
    assert t.get("same",locale="ps")=="old"
    assert confirm_catalog_import(t,"ps",raw,expected=plan["digest"],**policy)==plan
    assert t.get("same",locale="ps")=="new"
    with pytest.raises(RuntimeError):confirm_catalog_import(t,"ps",raw,expected=plan["digest"],**policy)

def test_changed_source_or_replacement_invalidates_confirmation(tmp_path):
    t=Translator(tmp_path)
    raw=b'{"a":"new"}'
    policy=dict(actor=1,authorize=lambda *a:True)
    plan=preview_catalog_import(t,"ps",raw,**policy)
    with pytest.raises(RuntimeError):
        confirm_catalog_import(t,"ps",b'{"a":"different"}',expected=plan["digest"],**policy)
    path=tmp_path/"ps.json"
    assert not path.exists()
    path.write_text('{"a":"concurrent"}')
    with pytest.raises(RuntimeError):
        confirm_catalog_import(t,"ps",raw,expected=plan["digest"],**policy)
    assert path.read_text()=='{"a":"concurrent"}'

def test_preview_permission_does_not_grant_publish(tmp_path):
    t=Translator(tmp_path)
    policy=dict(actor=1,authorize=lambda a,l,action:action=="preview")
    raw=b'{"a":"new"}'
    plan=preview_catalog_import(t,"ps",raw,**policy)
    with pytest.raises(PermissionError):
        confirm_catalog_import(t,"ps",raw,expected=plan["digest"],**policy)
    assert not (tmp_path/"ps.json").exists()
