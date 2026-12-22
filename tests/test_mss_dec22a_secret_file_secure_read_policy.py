from pyweb import config_secret_file as m
import pytest
import os
@pytest.fixture
def secret(tmp_path):
    p=tmp_path/'secret';p.write_text('value\n');p.chmod(0o600);return p

def test_secret_size_limit(secret):
    assert m.secret_size_limit(64)==64

def test_secret_decode(secret):
    assert m.secret_decode(b'abc\r\n')=='abc'

def test_secret_descriptor_policy(secret):
    assert _descriptor(secret).st_size==6

def test_read_private_secret(secret):
    assert m.read_private_secret(secret)=='value'

def test_secret_path_under_root(secret):
    assert m.secret_path_under_root(secret.parent,'secret')==secret

def test_read_secret_at(secret):
    assert m.read_secret_at(secret.parent,'secret')=='value'

def test_secret_file_inventory(secret):
    assert m.secret_file_inventory(secret.parent,['secret'])=={'secret':'value'}

def test_secret_require_length(secret):
    assert m.secret_require_length('abc',minimum=3)=='abc'

def test_secret_read_required(secret):
    assert m.secret_read_required(secret,minimum=5)=='value'

def test_secret_read_or_missing(secret):
    assert m.secret_read_or_missing(secret.parent,'missing') is None

def _descriptor(path):
    fd=os.open(path,os.O_RDONLY)
    try: return m.secret_descriptor_policy(fd)
    finally: os.close(fd)
def test_public_mode_denied(secret):
    secret.chmod(0o644)
    with pytest.raises(PermissionError): m.read_private_secret(secret)
def test_symlink_denied(secret):
    p=secret.parent/'link';p.symlink_to(secret)
    with pytest.raises(OSError): m.read_secret_at(secret.parent,'link')
