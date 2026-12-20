import pytest
import os
from pyweb.filesystem import Storage
from pyweb.storage_expiring_temporary_cleanup import cleanup_uploads
def create(d,name,stamp=1):
    p=d.root/name;p.parent.mkdir(parents=True,exist_ok=True);p.write_bytes(b'x');os.utime(p,(stamp,stamp));return p
def run(d,**kw):return cleanup_uploads(d,older_than=10,clock=lambda:100,**kw)

def test_dry_run(tmp_path):
    d=Storage(tmp_path);p=create(d,'.pyweb-upload-a');assert run(d)=={'selected':[p.name],'deleted':0} and p.exists()

def test_confirmed(tmp_path):
    d=Storage(tmp_path);p=create(d,'.pyweb-upload-a');assert run(d,confirmed=True)['deleted']==1 and not p.exists()

def test_fresh(tmp_path):
    d=Storage(tmp_path);p=create(d,'.pyweb-upload-a',95);assert run(d,confirmed=True)['deleted']==0 and p.exists()

def test_cutoff(tmp_path):
    d=Storage(tmp_path);p=create(d,'.pyweb-upload-a',90);assert run(d)['selected']==[]

def test_normal(tmp_path):
    d=Storage(tmp_path);p=create(d,'normal');assert run(d,confirmed=True)['deleted']==0 and p.exists()

def test_nested(tmp_path):
    d=Storage(tmp_path);create(d,'sub/.pyweb-upload-a');assert run(d)['selected']==['sub/.pyweb-upload-a']

def test_symlink(tmp_path):
    d=Storage(tmp_path);p=create(d,'normal');(tmp_path/'.pyweb-upload-link').symlink_to(p);assert run(d,confirmed=True)['deleted']==0 and p.exists()

def test_directory(tmp_path):
    d=Storage(tmp_path);(tmp_path/'.pyweb-upload-dir').mkdir();assert run(d)['selected']==[]

def test_limit(tmp_path):
    d=Storage(tmp_path);create(d,'.pyweb-upload-a');create(d,'.pyweb-upload-b');assert run(d,limit=1)['selected']==['.pyweb-upload-a']

def test_confirmation_type(tmp_path):
    with pytest.raises(ValueError):run(Storage(tmp_path),confirmed=1)
