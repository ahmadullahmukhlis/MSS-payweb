from pyweb import storage_verified_cross_disk_transfer as m
from io import BytesIO
import hashlib,pytest
class Disk:
    def __init__(self,items=()):self.items=dict(items)
    def open_read(self,k):return BytesIO(self.items[k])
    def put_stream(self,k,chunks,**kw):
        if k in self.items and not kw.get('overwrite',True):raise FileExistsError(k)
        self.items[k]=b''.join(chunks);return k
rows=[m.transfer_manifest_row('a','b',hashlib.sha256(b'x').hexdigest(),1,1)]

def test_transfer_plan_digest():
    assert len(m.transfer_plan_digest(rows))==64

def test_transfer_checkpoint():
    assert m.transfer_checkpoint(rows)['completed']==()

def test_transfer_checkpoint_validate():
    assert m.transfer_checkpoint_validate(rows,m.transfer_checkpoint(rows))['completed']==()

def test_transfer_checkpoint_pending():
    assert m.transfer_checkpoint_pending(rows,m.transfer_checkpoint(rows))==tuple(rows)

def test_transfer_checkpoint_ack():
    assert m.transfer_checkpoint_ack(rows,m.transfer_checkpoint(rows),'b')['completed']==('b',)

def test_transfer_checkpoint_report():
    assert m.transfer_checkpoint_report(rows,m.transfer_checkpoint(rows))['remaining']==1

def test_transfer_checkpoint_verify_completed():
    assert m.transfer_checkpoint_verify_completed(Disk([('b',b'x')]),rows,m.transfer_checkpoint(rows,['b']))[0]['bytes']==1

def test_transfer_resume():
    assert m.transfer_resume(Disk([('a',b'x')]),Disk(),rows,m.transfer_checkpoint(rows),lambda v:None,actor=1,authorize=lambda *v:True)['completed']==('b',)

def test_transfer_checkpoint_merge():
    assert m.transfer_checkpoint_merge(rows,m.transfer_checkpoint(rows),m.transfer_checkpoint(rows,['b']))['completed']==('b',)

def test_transfer_require_complete():
    assert m.transfer_require_complete(Disk([('b',b'x')]),rows,m.transfer_checkpoint(rows,['b']))[0]['bytes']==1

