import pytest
from zipfile import ZipFile
from pyweb import package_wheel_release_validation as m
def wheel(tmp_path,entries=None):
    path=tmp_path/'demo-1.0-py3-none-any.whl'
    with ZipFile(path,'w') as z:
        for name,data in (entries or {'demo/__init__.py':b'pass','demo-1.0.dist-info/METADATA':b'Name: demo\nVersion: 1.0\n','demo-1.0.dist-info/WHEEL':b'Wheel-Version: 1.0\n','demo-1.0.dist-info/RECORD':b''}).items():z.writestr(name,data)
    return path

def test_wheel_archive_policy():
    with pytest.raises(ValueError):m.wheel_archive_policy(max_entries=0)

def test_wheel_member_path():
    with pytest.raises(ValueError):m.wheel_member_path('../secret')

def test_wheel_archive_inventory(tmp_path):
    assert m.wheel_archive_inventory(wheel(tmp_path))['demo/__init__.py']['bytes']==4

def test_wheel_archive_sizes(tmp_path):
    assert m.wheel_archive_sizes(m.wheel_archive_inventory(wheel(tmp_path)))['entries']==4

def test_wheel_require_compression():
    with pytest.raises(ValueError):m.wheel_require_compression({'a':{'bytes':100,'compressed_bytes':1}},maximum_ratio=10)

def test_wheel_read_member(tmp_path):
    assert m.wheel_read_member(wheel(tmp_path),'demo/__init__.py')==b'pass'

def test_wheel_verify_crc(tmp_path):
    assert m.wheel_verify_crc(wheel(tmp_path))['entries']==4

def test_wheel_metadata_checked(tmp_path):
    assert m.wheel_metadata_checked(wheel(tmp_path))=={'name':'demo','version':'1.0'}

def test_wheel_archive_report(tmp_path):
    assert m.wheel_archive_report(wheel(tmp_path),name='demo',version='1.0')['valid']

def test_require_safe_wheel(tmp_path):
    with pytest.raises(ValueError):m.require_safe_wheel(wheel(tmp_path),name='wrong',version='1.0')
