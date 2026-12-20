from io import BytesIO
from pyweb.filesystem_stream_copy_budget import copy_stream

def test_partial_writes():
    class ShortWriter(BytesIO):
        def write(self,data):return super().write(data[:2])
    dest=ShortWriter()
    result=copy_stream(BytesIO(b"abcdef"),dest,chunk_size=4)
    assert result.bytes_written==6
    assert dest.getvalue()==b"abcdef"
