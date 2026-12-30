import pytest
from uuid import UUID
from pyweb.request_input import RequestInput


@pytest.mark.parametrize("value",["x"*36,"0"*36,"00000000-0000-0000-0000-00000000000z",None,7])
def test_uuid_array_normalizes_invalid_inputs(value):
    with pytest.raises(ValueError,match="Expected canonical UUID strings"):
        RequestInput({"ids":[value]}).uuid_array("ids")


def test_uuid_array_preserves_order_and_empty_arrays():
    value="abcdefab-1234-5678-9012-abcdefabcdef"
    assert RequestInput({"ids":[value.upper(),value]}).uuid_array("ids")==[UUID(value),UUID(value)]
    assert RequestInput({"ids":[]}).uuid_array("ids",maximum=0)==[]
