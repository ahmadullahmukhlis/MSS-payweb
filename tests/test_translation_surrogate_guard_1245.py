import pytest
from pyweb.localization import Translator

def test_invalid_unicode_catalog_preserves_previous_snapshot(tmp_path):
    path=tmp_path/"en.json"
    path.write_text('{"hello":"world"}',encoding="utf-8")
    translator=Translator(tmp_path)
    assert translator.get("hello")=="world"
    path.write_text(r'{"hello":"\ud800"}',encoding="utf-8")
    with pytest.raises(ValueError,match="Invalid Unicode"):translator.reload("en")
    assert translator.get("hello")=="world"
    path.write_text('{"hello":"سلام"}',encoding="utf-8")
    assert translator.reload("en")["hello"]=="سلام"
