from pyweb import release_wheel_record_integrity as m
import base64,hashlib,zipfile
import pytest
@pytest.fixture
def wheel(tmp_path):
    p=tmp_path/'demo.whl';data=b'abc'
    digest=base64.urlsafe_b64encode(hashlib.sha256(data).digest()).decode().rstrip('=')
    with zipfile.ZipFile(p,'w') as z:
        z.writestr('demo.py',data)
        z.writestr('demo.dist-info/RECORD',f'demo.py,sha256={digest},3\ndemo.dist-info/RECORD,,\n')
    return p

def test_verified_record_inventory(wheel):
    assert m.verified_record_inventory(wheel)['demo.py']==3

def test_wheel_file_names(wheel):
    assert m.wheel_file_names(wheel)==('demo.dist-info/RECORD','demo.py')

def test_wheel_payload_bytes(wheel):
    assert m.wheel_payload_bytes(wheel)==3

def test_wheel_record_name(wheel):
    assert m.wheel_record_name(wheel)=='demo.dist-info/RECORD'

def test_wheel_missing_members(wheel):
    assert m.wheel_missing_members(wheel,['missing'])==('missing',)

def test_wheel_require_members(wheel):
    assert m.wheel_require_members(wheel,['demo.py'])

def test_wheel_extension_counts(wheel):
    assert m.wheel_extension_counts(wheel)['.py']==1

def test_wheel_largest_members(wheel):
    assert m.wheel_largest_members(wheel,limit=1)[0][0]=='demo.dist-info/RECORD'

def test_wheel_inventory_diff(wheel):
    assert m.wheel_inventory_diff({'a':1},{'a':2})['size_changed']==('a',)

def test_wheel_release_report(wheel):
    assert m.wheel_release_report(wheel,required=['demo.py'])['ready']

