import pytest
from pyweb.config import Settings
from pyweb.config_safe_snapshot import save,load
def read(p,raw):
    p.write_bytes(raw)
    return load(p,database_url='sqlite://')

def test_roundtrip(tmp_path):
    p=tmp_path/'c';save(Settings(name='é'),p)
    assert load(p,database_url='sqlite://').name=='é'

def test_secret_omission(tmp_path):
    p=tmp_path/'c';save(Settings(database_url='secret'),p)
    assert 'secret' not in p.read_text()

def test_runtime_database(tmp_path):
    p=tmp_path/'c';save(Settings(),p)
    assert load(p,database_url='sqlite://').database_url=='sqlite://'

def test_duplicate(tmp_path):
    with pytest.raises(ValueError):read(tmp_path/'c',b'{"name":"a","name":"b","environment":"local","debug":false,"cors_origins":[]}')

def test_nonobject(tmp_path):
    with pytest.raises(ValueError):read(tmp_path/'c',b'[]')

def test_bad_debug(tmp_path):
    with pytest.raises(ValueError):read(tmp_path/'c',b'{"name":"a","environment":"local","debug":1,"cors_origins":[]}')

def test_read_budget(tmp_path):
    with pytest.raises(ValueError):read(tmp_path/'c',b' '*65537)

def test_write_budget_atomic(tmp_path):
    p=tmp_path/'c';save(Settings(),p);old=p.read_bytes()
    with pytest.raises(ValueError):save(Settings(name='x'*65536),p)
    assert p.read_bytes()==old

def test_invalid_utf8(tmp_path):
    with pytest.raises(UnicodeError):read(tmp_path/'c',bytes([255]))

def test_origins_roundtrip(tmp_path):
    p=tmp_path/'c';save(Settings(cors_origins=('https://example.test',)),p)
    assert load(p,database_url='sqlite://').cors_origins==('https://example.test',)
