from pathlib import Path
from tempfile import TemporaryDirectory
from threading import Lock
class S:
    def __init__(self,root):self.root=Path(root)
    def put_stream(self,name,chunks,**kwargs):return b''.join(chunks)
def _write(fn):
    with TemporaryDirectory() as root:return fn(S(root),'a',b'x',lock=Lock(),max_bytes=4,max_files=2)

from pyweb.storage_directory_usage_budget import quota_projection, quota_batch_projection, quota_batch_admission, quota_replacement, quota_release, quota_utilization, quota_require_batch, quota_fleet_report, quota_write_new, quota_admission_rule

def test_quota_projection():
    row={'files':1,'bytes':4,'truncated':False}
    assert quota_projection(row,added_bytes=2)['bytes']==6


def test_quota_batch_projection():
    row={'files':1,'bytes':4,'truncated':False}
    assert quota_batch_projection(row,[1,2])['files']==3


def test_quota_batch_admission():
    row={'files':1,'bytes':4,'truncated':False}
    assert quota_batch_admission(row,[1],max_bytes=5,max_files=2)['within_quota']


def test_quota_replacement():
    row={'files':1,'bytes':4,'truncated':False}
    assert quota_replacement(row,4,2)['bytes']==2


def test_quota_release():
    row={'files':1,'bytes':4,'truncated':False}
    assert quota_release(row,4)['files']==0


def test_quota_utilization():
    row={'files':1,'bytes':4,'truncated':False}
    assert quota_utilization(row,max_bytes=8,max_files=2)['bytes']==.5


def test_quota_require_batch():
    row={'files':1,'bytes':4,'truncated':False}
    assert quota_require_batch(row,[2],max_bytes=6,max_files=2)['bytes']==6


def test_quota_fleet_report():
    row={'files':1,'bytes':4,'truncated':False}
    assert quota_fleet_report({'a':row},{'a':{'max_bytes':8,'max_files':2}})['a']['within_quota']


def test_quota_write_new():
    row={'files':1,'bytes':4,'truncated':False}
    assert _write(quota_write_new)==b'x'


def test_quota_admission_rule():
    row={'files':1,'bytes':4,'truncated':False}
    assert quota_admission_rule(max_bytes=5,max_files=2)(row,1)
