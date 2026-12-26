import pytest
from pyweb.form_composite import CompositeForm
from pyweb.form_indexed_repeater import IndexedFormRepeater
from pyweb.form_typed_fields import Field

def test_impossible_composite_row_budget():
    a=IndexedFormRepeater("a",{"name":Field()},minimum_rows=2)
    b=IndexedFormRepeater("b",{"name":Field()},minimum_rows=2)
    with pytest.raises(ValueError,match="Minimum repeater"):
        CompositeForm(repeaters=[a,b],maximum_rows=3)
    assert CompositeForm(repeaters=[a,b],maximum_rows=4).maximum_rows==4
