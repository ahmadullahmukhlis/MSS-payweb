from io import BytesIO
import pytest
from pyweb.filesystem_content_signatures import signature_read,signature_stream

class ShortReader(BytesIO):
    def read(self,size):return super().read(min(1,size))

def test_short_reads_restore_position():
    source=ShortReader(b"%PDF-1.7 payload")
    assert signature_stream(source)=="application/pdf"
    assert source.tell()==0
    assert signature_read(source,maximum=8,preserve_position=False)==b"%PDF-1.7"
    assert source.tell()==8

def test_bad_reader_restores_position():
    class Bad(BytesIO):
        def read(self,size):return b"x"*(size+1)
    source=Bad(b"")
    with pytest.raises(ValueError):signature_read(source)
    assert source.tell()==0
