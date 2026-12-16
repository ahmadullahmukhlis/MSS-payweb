import pytest
from pyweb.localization import Translator

@pytest.fixture
def translator(tmp_path):
    (tmp_path/"en.json").write_text('{"hello":"Hello :name","item.one":"One","item.other":":count items"}')
    (tmp_path/"ps.json").write_text('{"local":"Local"}')
    return Translator(tmp_path)

def test_has_many(translator):
    assert translator.has_many(["hello","missing"],locale="ps")=={"hello":True,"missing":False}

def test_sources(translator):
    assert translator.source_locales(["local","hello","missing"],locale="ps-AF")=={"local":"ps","hello":"en","missing":None}

def test_exact_batch(translator):
    assert translator.get_many_exact(["hello","local"],locale="ps")=={"hello":"hello","local":"Local"}

def test_strict_batch(translator):
    assert translator.get_many_strict(["hello"],name="A")=={"hello":"Hello A"}
    with pytest.raises(ValueError):translator.get_many_strict(["hello"])

def test_plural_categories(translator):
    assert translator.plural_categories("item",locale="ps")==("one","other")
    assert translator.plural_categories("missing")==()
