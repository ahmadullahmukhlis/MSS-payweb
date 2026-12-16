import pytest
from pyweb.localization import Translator

@pytest.fixture
def translator(tmp_path):
    (tmp_path/"en.json").write_text('{"hello":"Hello"}')
    (tmp_path/"ps.json").write_text('{"hello":"Salam","bye":"Bye"}')
    return Translator(tmp_path)

def test_cached(translator):
    assert not translator.is_cached("en")
    translator.catalog("en")
    assert translator.is_cached("EN")

def test_preload(translator):
    assert translator.preload(["en","ps"])=={"en":1,"ps":2}
    assert translator.cached_locales()==("en","ps")

def test_forget_many(translator):
    translator.preload(["en","ps"])
    assert translator.forget_many(["en","missing"])==1
    assert translator.cached_locales()==("ps",)

def test_catalog_counts(translator):
    assert translator.catalog_counts(["en","ps"])=={"en":1,"ps":2}
    with pytest.raises(ValueError):translator.catalog_counts(["en","EN"])

def test_has_locale(translator):
    assert translator.has_locale("EN")
    assert not translator.has_locale("fr")
