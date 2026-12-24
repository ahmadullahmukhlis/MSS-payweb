import json
import pytest
from pyweb.localization import Translator


def catalog(root,name,value):
    (root/(name+".json")).write_text(json.dumps({"hello":value}),encoding="utf-8")


def test_lru_and_snapshot_identity(tmp_path):
    for name in ("en","fr","de"):
        catalog(tmp_path,name,name)
    translator=Translator(tmp_path,max_cached_locales=2)
    old=translator.catalog("en")
    translator.catalog("fr")
    assert translator.catalog("EN") is old
    translator.catalog("de")
    assert translator.cache_inventory()=={"capacity":2,"cached":2,"locales":("en","de")}
    assert not translator.is_cached("fr")
    assert old["hello"]=="en"
    with pytest.raises(TypeError):
        old["hello"]="changed"


def test_missing_locale_cache_is_bounded(tmp_path):
    translator=Translator(tmp_path,max_cached_locales=1)
    catalog(tmp_path,"en","hello")
    for name in ("fr","de","ps","fa"):
        assert translator.get("hello",locale=name)=="hello"
        assert translator.cache_inventory()["cached"]==1
    assert translator.cached_locales()==("en",)


def test_reload_failure_preserves_order_and_objects(tmp_path):
    catalog(tmp_path,"en","old")
    catalog(tmp_path,"fr","fr")
    translator=Translator(tmp_path,max_cached_locales=2)
    old=translator.catalog("en")
    translator.catalog("fr")
    (tmp_path/"en.json").write_text("{broken")
    with pytest.raises(ValueError):
        translator.reload("en")
    assert translator.cache_inventory()["locales"]==("en","fr")
    assert translator.catalog("en") is old


def test_batch_failure_restores_evicted_entries(tmp_path):
    catalog(tmp_path,"en","old")
    catalog(tmp_path,"fr","fr")
    translator=Translator(tmp_path,max_cached_locales=2)
    en=translator.catalog("en")
    fr=translator.catalog("fr")
    catalog(tmp_path,"de","de")
    (tmp_path/"ps.json").write_text("{broken")
    with pytest.raises(ValueError):
        translator.reload_many(["de","ps"])
    assert translator.cache_inventory()["locales"]==("en","fr")
    assert translator.catalog("en") is en and translator.catalog("fr") is fr


@pytest.mark.parametrize("capacity",[0,True,257])
def test_invalid_capacity(capacity):
    with pytest.raises(ValueError):
        Translator(max_cached_locales=capacity)
