import pytest
from pyweb.http_accept_language_parser import language_catalog_lookup_many

def test_translation_provenance():
    contract={"catalogs":{"en":{"a":"A","b":"B"},"ps":{"a":"PS"}},"default":"en"}
    result=language_catalog_lookup_many("ps",contract,["a","b","c"],fallback=True)
    assert result["language"]=="ps"
    assert result["translations"]["a"]["language"]=="ps"
    assert result["translations"]["b"]=={"text":"B","language":"en","missing":False}
    assert result["translations"]["c"]["missing"]
    assert language_catalog_lookup_many("ps",contract,["b"])["translations"]["b"]["missing"]

def test_duplicate_keys():
    with pytest.raises(ValueError):language_catalog_lookup_many("",{"catalogs":{"en":{}},"default":"en"},["a","a"])
