import pytest
from pyweb.orm_scoped_keyset_export import export_stream_response

def test_invalid_policy_before_access():
    for options in ({"maximum":0},{"maximum":True},{"format":"xml"}):
        with pytest.raises(ValueError):export_stream_response(None,[],actor="owner",authorize=lambda *args:pytest.fail("Unexpected authorization"),**options)
