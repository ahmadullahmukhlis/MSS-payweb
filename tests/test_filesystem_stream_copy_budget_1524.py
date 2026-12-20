import io,pytest
from pyweb.filesystem_stream_copy_budget import copy_stream
def test_copy():
    dest=io.BytesIO()
    r=copy_stream(io.BytesIO(b"abc"),dest,chunk_size=2)
    assert r.bytes_written==3
    assert r.chunks==2
    assert dest.getvalue()==b"abc"
    assert copy_stream(io.BytesIO(),dest).bytes_written==0
    with pytest.raises(ValueError): copy_stream(io.BytesIO(b"abc"),dest,maximum=2)
    with pytest.raises(TypeError): copy_stream(io.StringIO("a"),dest)
