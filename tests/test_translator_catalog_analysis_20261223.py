import json
import pytest
from pyweb.localization import Translator

@pytest.fixture
def translator(tmp_path):
    for name, rows in {
        "en": {"hello": "Hello :name", "bye": "Bye", "shared": "Same"},
        "fr": {"hello": "Bonjour :name", "shared": "Same", "extra": "Extra"}
    }.items():
        (tmp_path / (name + ".json")).write_text(json.dumps(rows))
    return Translator(tmp_path)


def test_fallback_chain(translator):
    assert translator.fallback_chain("fr-CA") == ("fr-ca", "fr", "en")

def test_coverage_ratio(translator):
    assert translator.coverage_ratio("fr") == 2 / 3

def test_unchanged_keys(translator):
    assert translator.unchanged_keys("fr") == ("shared",)

def test_changed_keys(translator):
    assert translator.changed_keys("fr") == ("hello",)

def test_empty_keys(translator):
    assert translator.empty_keys("fr") == ()

def test_union_keys(translator):
    assert translator.union_keys(["en", "fr"]) == ("bye", "extra", "hello", "shared")

def test_key_locales(translator):
    assert translator.key_locales("bye", ["en", "fr"]) == ("en",)

def test_catalog_digest(translator):
    assert len(translator.catalog_digest("fr")) == 64 and translator.catalog_digest("fr") != translator.catalog_digest("en")

def test_key_usage_report(translator):
    assert translator.key_usage_report(["bye", "missing"], locale="fr") == {"bye": {"source": "en", "fallback": True, "missing": False}, "missing": {"source": None, "fallback": False, "missing": True}}

def test_get_with_parameters(translator):
    assert translator.get_with_parameters({"hello": {"name": "Ali"}, "bye": {}}, locale="fr") == {"hello": "Bonjour Ali", "bye": "Bye"}

def test_invalid_entries(translator):
    with pytest.raises(ValueError):
        translator.get_with_parameters({"hello": {"locale": "fr"}})
