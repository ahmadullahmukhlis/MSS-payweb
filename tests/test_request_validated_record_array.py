import pytest
from pyweb.request_input import RequestInput
from pyweb.validation import ValidationError

def test_validated_records():
    source = RequestInput({"items": [{"id":1},{"id":2}]})
    records = source.validated_records("items", {"id":"required|integer"})
    assert tuple(row.strict_integer("id") for row in records) == (1,2)
    assert source.all() == {"items":[{"id":1},{"id":2}]}

def test_indexed_errors():
    source = RequestInput({"items":[{"id":1},{"id":"bad"},{"id":3,"extra":True}]})
    with pytest.raises(ValidationError) as error:
        source.validated_records("items", {"id":"required|integer"})
    assert set(error.value.errors) == {"items.1.id","items.2"}

@pytest.mark.parametrize("data", [{},{"items":None},{"items":[1]},{"items":[{},{}]}])
def test_invalid_records(data):
    with pytest.raises(ValidationError):
        RequestInput(data).validated_records("items", {"id":"required|integer"}, maximum=1)
