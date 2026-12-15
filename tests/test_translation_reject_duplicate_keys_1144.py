import pytest
from pyweb.localization import Translator
def test_duplicate_translation_keys_are_rejected(tmp_path):
    path=tmp_path/"en.json"
    path.write_text('{"a":"first","a":"second"}')
    t=Translator(tmp_path)
    with pytest.raises(ValueError,match="Duplicate translation key"):t.catalog("en")
    path.write_text('{"a":"fixed"}')
    assert t.get("a")=="fixed"
