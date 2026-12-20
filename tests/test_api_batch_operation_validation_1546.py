import pytest
from pyweb.api_batch_operation_validation import validate_batch

def test_batch():
    row={"id":"a","action":"create","data":{"items":[1]}}
    assert validate_batch([],{"create"})==()
    result=validate_batch([row],{"create"})
    assert result[0].operation_id=="a"
    row["data"]["items"].append(2)
    assert result[0].data=={"items":[1]}
    with pytest.raises(ValueError): validate_batch([row,row],{"create"})
    with pytest.raises(ValueError): validate_batch([row],{"delete"})
    with pytest.raises(ValueError): validate_batch([row],{"create"},maximum=0)
