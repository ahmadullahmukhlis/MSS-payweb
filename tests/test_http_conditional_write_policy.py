import pytest
from fastapi import HTTPException
from pyweb.http_conditional_write_policy import require_if_match

def test_preconditions():
    assert require_if_match('"v1", "v2"','"v2"') is None
    for header,status in [(None,428),('W/"v2"',412),('"old"',412)]:
        with pytest.raises(HTTPException) as error:require_if_match(header,'"v2"')
        assert error.value.status_code==status
