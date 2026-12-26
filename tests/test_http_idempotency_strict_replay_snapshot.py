import pytest
from pyweb.http_idempotency_fingerprint import idempotency_snapshot,idempotency_snapshot_document,idempotency_snapshot_load

def test_replay_contract():
    for status in (204,205):
        with pytest.raises(ValueError):idempotency_snapshot(status,b"x")
        assert idempotency_snapshot(status,b"")["body"]==b""
    with pytest.raises(ValueError):idempotency_snapshot(200,b"",{"ETag":"a","etag":"b"})
    with pytest.raises(ValueError):idempotency_snapshot(200,b"",{"ETag":"x"*8193})
    row=idempotency_snapshot(201,b"ok",{"Location":"/items/1"})
    assert idempotency_snapshot_load(idempotency_snapshot_document(row))==row
