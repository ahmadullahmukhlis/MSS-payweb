import pytest,hashlib
from pyweb import storage_resumable_upload as m
from pyweb.filesystem import Storage
D=hashlib.sha256(b'abc').hexdigest()
@pytest.fixture
def uploads():
    x=m.ResumableUploads(max_total=100)
    try:yield x
    finally:x.close()

def test_init():
    with pytest.raises(ValueError):m.ResumableUploads(max_sessions=0)

def test__row(uploads):
    with pytest.raises(LookupError):uploads._row('u','missing')

def test_start(uploads):
    i=uploads.start('u',3,D);assert len(i)==32

def test_append(uploads):
    i=uploads.start('u',3,D);assert uploads.append('u',i,0,b'a')==1
    with pytest.raises(ValueError):uploads.append('u',i,0,b'b')

def test_status(uploads):
    i=uploads.start('u',3,D);assert uploads.status('u',i)['offset']==0
    with pytest.raises(LookupError):uploads.status('other',i)

def test_complete(uploads,tmp_path):
    i=uploads.start('u',3,D);uploads.append('u',i,0,b'abc');d=Storage(tmp_path);assert uploads.complete('u',i,d,'file')['bytes']==3 and d.get('file')==b'abc'

def test_abort(uploads):
    i=uploads.start('u',3,D);assert uploads.abort('u',i)

def test_prune():
    clock=[0];x=m.ResumableUploads(clock=lambda:clock[0]);x.start('u',3,D,ttl=1);clock[0]=2;assert x.prune()==1;x.close()

def test_active_for(uploads):
    i=uploads.start('u',3,D);assert uploads.active_for('u')==(i,) and uploads.active_for('other')==()

def test_capacity(uploads):
    uploads.start('u',3,D);assert uploads.capacity()['bytes_remaining']==97

def test_close(uploads):
    uploads.close()
    with pytest.raises(RuntimeError):uploads.start('u',3,D)
