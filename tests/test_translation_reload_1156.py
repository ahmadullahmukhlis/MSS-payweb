import pytest
from pyweb.localization import Translator
def test_reload_preserves_previous_catalog_on_failure(tmp_path):
    file=tmp_path/"en.json"
    file.write_text('{"hello":"old"}',encoding="utf-8")
    translator=Translator(tmp_path)
    assert translator.catalog("en")["hello"]=="old"
    file.write_text('{"hello":',encoding="utf-8")
    with pytest.raises(ValueError):translator.reload("en")
    assert translator.catalog("en")["hello"]=="old"
    file.write_text('{"hello":"new"}',encoding="utf-8")
    assert translator.reload("en")["hello"]=="new"
