import pytest
from pyweb.http_response_stream_budget import spool_verified_response,spool_policy

def test_missing_digest_before_read():
    def chunks():
        raise AssertionError("must not consume without digest")
        yield b"x"
    with pytest.raises(ValueError):spool_verified_response(chunks(),spool_policy(100),None)
