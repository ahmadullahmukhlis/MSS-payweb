from pyweb import storage_bounded_text_codec as m
import io,pytest
class Disk:
    def __init__(self):self.data={'a':b'hello\nworld'}
    def open_read(self,k):return io.BytesIO(self.data[k])
    def put_stream(self,k,chunks,**options):self.data[k]=b''.join(chunks);return k
def disk():return m.TextDisk(Disk(),max_bytes=100)

def test_transform_preview():
    assert disk().transform_preview('a',str.upper)['text']=='HELLO\nWORLD'

def test_transform_copy():
    assert disk().transform_copy('a','b',str.upper)=='b'

def test_transform_authorized():
    assert disk().transform_authorized('a','b',str.upper,actor=1,authorize=lambda *v:True)=='b'

def test_filter_lines_to():
    assert disk().filter_lines_to('a','b',lambda v:v=='hello')=='b'

def test_map_lines_to():
    assert disk().map_lines_to('a','b',str.upper)=='b'

def test_read_with_encoding():
    assert disk().read_with_encoding('a','utf-8')=='hello\nworld'

def test_transcode_to_utf8():
    assert disk().transcode_to_utf8('a','b','utf-8')=='b'

def test_read_line_batches():
    assert disk().read_line_batches('a',size=1)==(('hello',),('world',))

def test_require_line_length():
    assert disk().require_line_length('a',5)==('hello','world')

def test_text_compare():
    assert disk().text_compare('a','a')['equal']

