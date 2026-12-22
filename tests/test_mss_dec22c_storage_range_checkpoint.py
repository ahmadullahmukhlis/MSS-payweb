from pyweb import storage_bounded_range_reader as m
import io,hashlib,pytest
class Disk:
    def open_read(self,name):return io.BytesIO(b'abcdef')
spans=[(0,2),(3,5)]

def test_range_checkpoint():
    assert m.range_checkpoint(6,spans)['size']==6

def test_range_checkpoint_validate():
    assert m.range_checkpoint_validate(m.range_checkpoint(6,spans))['completed']==()

def test_range_checkpoint_pending():
    assert m.range_checkpoint_pending(m.range_checkpoint(6,spans))==((0,(0,2)),(1,(3,5)))

def test_range_checkpoint_ack():
    assert m.range_checkpoint_ack(m.range_checkpoint(6,spans),0)['completed']==(0,)

def test_range_checkpoint_report():
    assert m.range_checkpoint_report(m.range_checkpoint(6,spans))['remaining']==6

def test_range_checkpoint_merge():
    assert m.range_checkpoint_merge(m.range_checkpoint(6,spans),m.range_checkpoint_ack(m.range_checkpoint(6,spans),1))['completed']==(1,)

def test_range_checkpoint_digest():
    assert len(m.range_checkpoint_digest(m.range_checkpoint(6,spans)))==64

def test_range_checkpoint_verify():
    assert m.range_checkpoint_verify(m.range_checkpoint(6,spans),m.range_checkpoint_digest(m.range_checkpoint(6,spans)))['size']==6

def test_range_checkpoint_read():
    assert m.range_checkpoint_read(Disk(),'x',m.range_checkpoint(6,spans),[hashlib.sha256(v).hexdigest() for v in (b'abc',b'def')],actor=1,authorize=lambda *a:True)==((0,b'abc'),(1,b'def'))

def test_range_checkpoint_require_complete():
    assert m.range_checkpoint_require_complete(m.range_checkpoint_ack(m.range_checkpoint_ack(m.range_checkpoint(6,spans),0),1))['complete']

