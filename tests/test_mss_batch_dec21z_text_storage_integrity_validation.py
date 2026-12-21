from pyweb.storage_bounded_text_codec import TextDisk
import io
import pytest
class Disk:
    def __init__(self): self.data={}
    def put_stream(self,name,chunks,*,max_bytes,overwrite=True):
        if not overwrite and name in self.data: raise FileExistsError(name)
        self.data[name]=b''.join(chunks);return len(self.data[name])
    def open_read(self,name): return io.BytesIO(self.data[name])
def sample():
    disk=TextDisk(Disk(),max_bytes=100)
    disk.put('a','Hello\nWorld\n')
    return disk

def test_encode_checked():
    assert sample().encode_checked('é')==b'\xc3\xa9'

def test_text_report():
    assert sample().text_report('a')['lines']==2

def test_require_digest():
    assert _verified()=='Hello\nWorld\n'

def test_put_verified():
    assert _put_verified()==3

def test_text_prefix():
    assert sample().text_prefix('a',5)=='Hello'

def test_text_suffix():
    assert sample().text_suffix('a',0)==''

def test_read_required_lines():
    assert sample().read_required_lines('a',minimum=2,maximum=2)==('Hello','World')

def test_text_manifest():
    assert len(sample().text_manifest(['a'])['a'])==64

def test_verify_manifest():
    assert _manifest()

def test_copy_verified():
    assert _copy()=='Hello\nWorld\n'

def _verified():
    d=sample();return d.require_digest('a',d.text_digest('a'))
def _put_verified():
    import hashlib
    return sample().put_verified('b','abc',hashlib.sha256(b'abc').hexdigest())
def _manifest():
    d=sample();manifest=d.text_manifest(['a']);return d.verify_manifest(manifest)==manifest
def _copy():
    d=sample();d.copy_verified('a','b',d.text_digest('a'));return d.get('b')
def test_mismatch_before_write():
    d=sample()
    with pytest.raises(ValueError): d.put_verified('a','changed','0'*64)
    assert d.get('a')=='Hello\nWorld\n'
