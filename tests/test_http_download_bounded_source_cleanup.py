import pytest
from pyweb.http_streamed_response_digest import bounded_download

def test_source_cleanup():
    closed=[]
    def source():
        try:
            yield b"a"
            yield b"b"
        finally:closed.append(True)
    stream=bounded_download(source(),max_bytes=1)
    assert next(stream)==b"a"
    with pytest.raises(ValueError):next(stream)
    assert closed==[True]
    stream=bounded_download(source(),max_bytes=2)
    next(stream)
    stream.close()
    assert closed==[True,True]
