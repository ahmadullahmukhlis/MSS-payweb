from urllib.parse import urlencode
import pytest
from pyweb.form_indexed_repeater import IndexedFormRepeater
from pyweb.form_typed_fields import Field
from pyweb.form_urlencoded import FormData

def test_composite_unique():
    repeater=IndexedFormRepeater("items",{"sku":Field(),"warehouse":Field()},unique_by=["sku","warehouse"])
    def decode(warehouse):
        data={"items[0][sku]":"A","items[0][warehouse]":"north","items[1][sku]":"A","items[1][warehouse]":warehouse}
        return repeater.decode(FormData(urlencode(data).encode()))
    assert len(decode("south")["items"])==2
    with pytest.raises(ValueError,match="Duplicate"):decode("north")
    with pytest.raises(ValueError):IndexedFormRepeater("items",{"sku":Field()},unique_by=["sku","sku"])
