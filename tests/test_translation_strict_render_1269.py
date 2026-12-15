import pytest
from pyweb.localization import Translator

def test_strict_translation_requires_all_placeholders(tmp_path):
    (tmp_path/"en.json").write_text('{"hello":"Hello :name, :count items"}',encoding="utf-8")
    translator=Translator(tmp_path)
    assert translator.get_strict("hello",locale="ps",name="A",count=0)=="Hello A, 0 items"
    with pytest.raises(ValueError,match="count"):translator.get_strict("hello",name="A")
    with pytest.raises(KeyError):translator.get_strict("missing")
