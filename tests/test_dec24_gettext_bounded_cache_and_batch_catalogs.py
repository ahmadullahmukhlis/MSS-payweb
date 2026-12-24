import pytest
from pyweb.localization_gettext import GettextCatalogs

def test_lru_and_snapshot_isolation(tmp_path):
    c=GettextCatalogs(tmp_path,cache_capacity=2)
    first=c.load("en")
    first.add_fallback(first)
    assert c.gettext("en","hello")=="hello"
    c.preload([("fr","messages"),("de","messages")])
    assert not c.is_cached("en")
    assert c.cache_inventory()=={"capacity":2,"cached":(("fr","messages"),("de","messages"))}
    c.load("fr")
    assert c.cache_inventory()["cached"]==(("de","messages"),("fr","messages"))
    assert c.forget("de")
    assert c.forget_many([("fr","messages"),("en","messages")])==(("fr","messages"),)

def test_failed_preload_and_reload_restore_lru(tmp_path):
    c=GettextCatalogs(tmp_path,cache_capacity=2)
    c.preload([("en","messages"),("fr","messages")])
    old=c.cache_inventory()
    path=c.path("de")
    path.parent.mkdir(parents=True)
    path.write_bytes(b"not a gettext catalog")
    for operation in (c.preload,c.reload_many):
        with pytest.raises((OSError,ValueError)):
            operation([("es","messages"),("de","messages")])
        assert c.cache_inventory()==old
    assert c.exists("de")
    assert c.catalog_sizes([("de","messages"),("en","messages")])=={
        ("de","messages"):len(path.read_bytes()),("en","messages"):None}

def test_batch_translation(tmp_path):
    c=GettextCatalogs(tmp_path)
    assert c.gettext_many("fr",["hello","world","hello"])==("hello","world","hello")
    assert c.ngettext_many("fr",[("one","many",1),("one","many",0)])==("one","many")
    with pytest.raises(ValueError):c.ngettext_many("fr",[("one","many",True)])
    with pytest.raises(ValueError):c.preload([("EN","messages"),("en","messages")])
    with pytest.raises(ValueError):c.gettext_many("fr","hello")
