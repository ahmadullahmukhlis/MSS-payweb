from pyweb import storage_expiring_temporary_cleanup as m
import pytest,threading
from types import SimpleNamespace
row={'name':'.pyweb-upload-a','bytes':3,'mtime_ns':1,'device':1,'inode':1}
p={'cutoff':100,'candidates':(row,),'possibly_truncated':False}

def test_cleanup_plan_validate():
    assert m.cleanup_plan_validate(p)==p

def test_cleanup_plan_digest():
    assert len(m.cleanup_plan_digest(p))==64

def test_cleanup_plan_verify():
    assert m.cleanup_plan_verify(p,m.cleanup_plan_digest(p))==p

def test_cleanup_plan_select():
    assert m.cleanup_plan_select(p,[row['name']])==p

def test_cleanup_plan_budget():
    assert m.cleanup_plan_budget(p,max_bytes=3,max_files=1)==p

def test_cleanup_plan_preview_document():
    assert m.cleanup_plan_preview_document(p)['items']==[row]

def test_cleanup_plan_execute():
    assert _execute()['deleted']==('.pyweb-upload-a',)

def test_cleanup_plan_result():
    assert m.cleanup_plan_result(p,{'deleted':(row['name'],),'skipped':()})['deleted_bytes']==3

def test_cleanup_plan_require_success():
    assert m.cleanup_plan_require_success(p,{'deleted':(row['name'],),'skipped':()})['deleted']==1

def test_cleanup_plan_retry():
    assert m.cleanup_plan_retry(p,{'deleted':(),'skipped':(row['name'],)})==p

def _execute():
    from tempfile import TemporaryDirectory
    from pathlib import Path
    import os,time
    with TemporaryDirectory() as root:
        path=Path(root)/'.pyweb-upload-a';path.write_bytes(b'abc');os.utime(path,(1,1))
        s=SimpleNamespace(root=Path(root));plan=m.cleanup_plan(s,older_than=10,clock=time.time)
        return m.cleanup_plan_execute(s,plan,m.cleanup_plan_digest(plan),actor=1,authorize=lambda *v:True,confirmed=True,lock=threading.Lock(),max_bytes=3,max_files=1)
