from pyweb import storage_ndjson_import_validation as m
import io,pytest
class Disk:
    def open_read(self,name):return io.BytesIO(b'{"id":1}\n{"id":2}\n')
def plan():return m.record_import_plan(Disk(),'x',identity='id')

def test_import_plan_validate():
    assert m.import_plan_validate(plan())['count']==2

def test_import_plan_digest():
    assert len(m.import_plan_digest(plan()))==64

def test_import_checkpoint():
    assert m.import_checkpoint(plan())['offset']==0

def test_import_checkpoint_validate():
    assert m.import_checkpoint_validate(plan(),m.import_checkpoint(plan(),1))['offset']==1

def test_import_checkpoint_pending():
    assert m.import_checkpoint_pending(plan(),m.import_checkpoint(plan(),1))==({'id':2},)

def test_import_checkpoint_advance():
    assert m.import_checkpoint_advance(plan(),m.import_checkpoint(plan()),1)['offset']==1

def test_import_checkpoint_report():
    assert m.import_checkpoint_report(plan(),m.import_checkpoint(plan(),2))['complete']

def test_import_checkpoint_transaction():
    assert _consume()['offset']==1

def test_import_checkpoint_authorized():
    assert _consume(True)['offset']==1

def test_import_checkpoint_require_complete():
    assert m.import_checkpoint_require_complete(plan(),m.import_checkpoint(plan(),2))['remaining']==0

def _consume(auth=False):
    from contextlib import nullcontext
    from types import SimpleNamespace
    db=SimpleNamespace(transaction=lambda:nullcontext(None));p=plan();c=m.import_checkpoint(p)
    if auth:return m.import_checkpoint_authorized(db,p,c,lambda *v:None,actor=1,authorize=lambda *v:True,batch_size=1)
    return m.import_checkpoint_transaction(db,p,c,lambda *v:None,batch_size=1)
