from contextlib import contextmanager
import hashlib
import io
import pytest
from pyweb.filesystem import Storage


def test_verified_copy_closes_reader_when_publication_fails(tmp_path,monkeypatch):
    disk=Storage(tmp_path)
    closed=[]
    @contextmanager
    def source(name):
        stream=io.BytesIO(b"hello")
        try:yield stream
        finally:
            stream.close()
            closed.append(True)
    retained=[]
    def publish(name,chunks,**kwargs):
        retained.append(chunks)
        assert next(chunks)==b"hello"
        raise ValueError("publication failed")
    monkeypatch.setattr(disk,"open_read",source)
    monkeypatch.setattr(disk,"put_stream",publish)
    with pytest.raises(ValueError,match="publication failed"):
        disk.copy_verified("source","dest",hashlib.sha256(b"hello").hexdigest())
    assert closed==[True]
    assert retained[0].gi_frame is None
