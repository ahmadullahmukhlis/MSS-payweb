import pytest
from zipfile import ZipFile
from pyweb import storage_zip_extract as m
def archive(tmp_path,rows=None):
    p=tmp_path/'sample.zip'
    with ZipFile(p,'w') as z:
        for name,data in (rows or {'a.txt':b'x','dir/b.txt':b'y'}).items():z.writestr(name,data)
    return p

def test_zip_policy():
    with pytest.raises(ValueError):m.zip_policy(max_ratio=0)

def test_zip_member_path():
    with pytest.raises(ValueError):m.zip_member_path('../secret')

def test_zip_member_metadata(tmp_path):
    with ZipFile(archive(tmp_path)) as z:assert m.zip_member_metadata(z.infolist()[0],max_member=10,max_ratio=100)['bytes']==1

def test_zip_inventory(tmp_path):
    with ZipFile(archive(tmp_path)) as z:assert len(m.zip_inventory(z))==2

def test_zip_chunks(tmp_path):
    with ZipFile(archive(tmp_path)) as z:assert b''.join(m.zip_chunks(z,m.zip_inventory(z)['a.txt']))==b'x'

def test_zip_manifest(tmp_path):
    assert m.zip_manifest(archive(tmp_path))['a.txt']['bytes']==1

def test_zip_read(tmp_path):
    assert m.zip_read(archive(tmp_path),'a.txt')==b'x'

def test_zip_extract_new(tmp_path):
    p=m.zip_extract_new(archive(tmp_path),tmp_path,'unpacked');assert (p/'dir/b.txt').read_bytes()==b'y'

def test_zip_verify(tmp_path):
    p=archive(tmp_path);assert m.zip_verify(p,m.zip_manifest(p))

def test_zip_extract_authorized(tmp_path):
    with pytest.raises(PermissionError):m.zip_extract_authorized(None,tmp_path,'x',actor='u',authorize=lambda *a:False)
