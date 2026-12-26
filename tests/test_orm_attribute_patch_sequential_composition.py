import pytest
from pyweb.orm_attribute_changes import AttributeChanges,attribute_patch,compose_attribute_patches,apply_attribute_patch

def test_composition():
    base={"a":1,"b":2}
    middle={"a":3,"c":None}
    final={"a":1,"c":4}
    first=attribute_patch(AttributeChanges(base),middle)
    second=attribute_patch(AttributeChanges(middle),final)
    combined=compose_attribute_patches(first,second)
    assert apply_attribute_patch(base,combined)==final
    assert "a" not in combined
    with pytest.raises(ValueError):
        compose_attribute_patches(first,attribute_patch(AttributeChanges({"a":99}),{"a":1}))
