import pytest
from pyweb.localization import Translator

@pytest.fixture
def translator(tmp_path):
    (tmp_path/"en.json").write_text('{"hello":"Hello :name","bye":"Bye"}')
    (tmp_path/"ps.json").write_text('{"hello":"Salam :name"}')
    return Translator(tmp_path)

def test_missing(translator):assert translator.missing_many(["hello","unknown"])==["unknown"]

def test_present(translator):assert translator.present_many(["hello","unknown"])==["hello"]

def test_parameters(translator):assert translator.parameters_many(["hello","bye"])=={"hello":["name"],"bye":[]}

def test_fallback(translator):assert translator.fallback_keys(["hello","bye","unknown"],locale="ps")==["bye"]

def test_shared(translator):assert translator.shared_keys(["en","ps"])==["hello"]
