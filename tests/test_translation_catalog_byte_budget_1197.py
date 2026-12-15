import pytest
from pyweb.localization import Translator

def test_oversized_catalog_is_rejected(tmp_path):
    path=tmp_path/"en.json"
    path.write_bytes(b" "*(4*1024*1024+1))
    translator=Translator(tmp_path)
    with pytest.raises(ValueError,match="byte budget"):translator.catalog("en")
    path.write_text('{"hello":"world"}',encoding="utf-8")
    assert translator.catalog("en")["hello"]=="world"
