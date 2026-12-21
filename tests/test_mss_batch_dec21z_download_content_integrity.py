from pyweb import http_streamed_response_digest as m
import hashlib
import pytest
d=hashlib.sha256(b'abc').hexdigest()
row={'bytes':3,'chunks':1,'sha256':d}

def test_content_manifest():
    assert m.content_manifest(row)=={'bytes':3,'sha256':d}

def test_content_matches():
    assert m.content_matches(row,{**row,'chunks':3})

def test_require_content_match():
    assert m.require_content_match(row,row)==row

def test_verify_content_report():
    assert m.verify_content_report([b'a',b'bc'],row)['chunks']==2

def test_content_manifest_json():
    assert m.content_manifest_json(row).startswith('{"bytes":3')

def test_content_verify_file():
    assert _file()['bytes']==3

def test_verified_content_write():
    assert _write()==(3,b'abc')

def test_verified_content_atomic():
    assert _atomic()==b'abc'

def test_content_manifest_changes():
    assert m.content_manifest_changes(row,row)=={'size_delta':0,'digest_changed':False}

def test_require_content_size():
    assert m.require_content_size(row,size=3)==row

def _file():
    from tempfile import TemporaryDirectory
    from pathlib import Path
    with TemporaryDirectory() as directory:
        p=Path(directory)/'file';p.write_bytes(b'abc')
        return m.content_verify_file(p,row,chunk_size=1)
def _write():
    output=[];n=m.verified_content_write([b'a',b'bc'],row,output.append)
    return n,b''.join(output)
def _atomic():
    from tempfile import TemporaryDirectory
    from pathlib import Path
    with TemporaryDirectory() as directory:
        p=Path(directory)/'file';m.verified_content_atomic(p,[b'abc'],row)
        with pytest.raises(FileExistsError): m.verified_content_atomic(p,[b'abc'],row)
        return p.read_bytes()
def test_bad_digest_no_write():
    out=[]
    with pytest.raises(ValueError): m.verified_content_write([b'bad'],row,out.append)
    assert out==[]
