import pytest
from pyweb.localization import Translator

def test_locale_identifier_budget(tmp_path):
    translator=Translator(tmp_path)
    oversized="en"+"-abcd"*30
    with pytest.raises(ValueError,match="Invalid locale"):translator.catalog(oversized)
    assert translator.catalog("ps_AF")=={}
    with pytest.raises(ValueError):Translator(tmp_path,fallback=oversized)
