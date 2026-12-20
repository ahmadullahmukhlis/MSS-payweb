import pytest
from pyweb import deployment_config_file_size_contract as m
def write(tmp_path,raw):
    p=tmp_path/"config.json";p.write_bytes(raw);return p

def test_validate_budget():
    with pytest.raises(ValueError):m.validate_budget(True)

def test_read_config_bytes(tmp_path):
    with pytest.raises(ValueError):m.read_config_bytes(write(tmp_path,b"{}"),max_bytes=1)

def test_decode_config():
    with pytest.raises(ValueError):m.decode_config(b'{"x":1e999}')

def test_validate_keys():
    with pytest.raises(ValueError):m.validate_keys({"a":1},allowed=[])

def test_validate_types():
    with pytest.raises(ValueError):m.validate_types({"x":True},{"x":int})

def test_load_checked(tmp_path):
    assert m.load_checked(write(tmp_path,b'{"x":1}'),types={"x":int})=={"x":1}

def test_config_digest():
    assert m.config_digest({"a":1,"b":2})==m.config_digest({"b":2,"a":1})

def test_config_changes():
    assert m.config_changes({"a":1},{"a":True})["changed"]==("a",)

def test_config_report(tmp_path):
    assert m.config_report(write(tmp_path,b'{"x":1}'))["count"]==1

def test_require_config_digest(tmp_path):
    with pytest.raises(ValueError):m.require_config_digest(write(tmp_path,b"{}"),"bad")
