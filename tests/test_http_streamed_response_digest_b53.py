import pytest
import hashlib
from pyweb.http_streamed_response_digest import verify_download as download
def sha(data):return hashlib.sha256(data).hexdigest()

def test_legacy():
    out=[];assert download([b'a',b'b'],sha(b'ab'),out.append)==2 and out==[b'a',b'b']

def test_staged():
    out=[];assert download([b'a',b'b'],sha(b'ab'),out.append,verify_before_write=True)==2 and b''.join(out)==b'ab'

def test_digest_failure():
    out=[]
    with pytest.raises(ValueError):download([b'a'],sha(b'b'),out.append,verify_before_write=True)
    assert out==[]

def test_size_failure():
    out=[]
    with pytest.raises(ValueError):download([b'ab'],sha(b'ab'),out.append,max_bytes=1,verify_before_write=True)
    assert out==[]

def test_chunk_budget():
    out=[]
    with pytest.raises(ValueError):download([b'',b''],sha(b''),out.append,max_chunks=1,verify_before_write=True)
    assert out==[]

def test_empty():
    out=[];assert download([],sha(b''),out.append,verify_before_write=True)==0 and out==[]

def test_exact():
    assert download([b'ab'],sha(b'ab'),lambda _:None,max_bytes=2)==2

def test_wrong_type():
    with pytest.raises(TypeError):download(['a'],sha(b'a'),lambda _:None)

def test_invalid_policy():
    with pytest.raises(ValueError):download([],sha(b''),lambda _:None,verify_before_write=1)

def test_invalid_digest():
    with pytest.raises(ValueError):download([],'x'*64,lambda _:None)
