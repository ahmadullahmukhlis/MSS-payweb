from types import SimpleNamespace
from contextlib import nullcontext

from pyweb.queue_transactional_dispatch_batch import batch_handler_policy, prepare_allowed_batch, batch_delay_bounds, batch_payload_budget_remaining, batch_require_nonempty, batch_plan_fingerprint, dispatch_batch_savepoint, dispatch_allowed_savepoint, dispatch_authorized_savepoint, dispatch_fingerprint_savepoint

def test_batch_handler_policy():
    queue=SimpleNamespace(handlers={'work':None},dispatch=lambda name,payload,**kw:name);items=[('work',{},2)]
    session=SimpleNamespace(in_transaction=lambda:True,begin_nested=lambda:nullcontext())
    assert batch_handler_policy(queue,['work'])==frozenset({'work'})


def test_prepare_allowed_batch():
    queue=SimpleNamespace(handlers={'work':None},dispatch=lambda name,payload,**kw:name);items=[('work',{},2)]
    session=SimpleNamespace(in_transaction=lambda:True,begin_nested=lambda:nullcontext())
    assert len(prepare_allowed_batch(queue,items,allowed=['work']))==1


def test_batch_delay_bounds():
    queue=SimpleNamespace(handlers={'work':None},dispatch=lambda name,payload,**kw:name);items=[('work',{},2)]
    session=SimpleNamespace(in_transaction=lambda:True,begin_nested=lambda:nullcontext())
    assert batch_delay_bounds(queue,items)=={'minimum':2,'maximum':2}


def test_batch_payload_budget_remaining():
    queue=SimpleNamespace(handlers={'work':None},dispatch=lambda name,payload,**kw:name);items=[('work',{},2)]
    session=SimpleNamespace(in_transaction=lambda:True,begin_nested=lambda:nullcontext())
    assert batch_payload_budget_remaining(queue,items,max_total_bytes=10)==8


def test_batch_require_nonempty():
    queue=SimpleNamespace(handlers={'work':None},dispatch=lambda name,payload,**kw:name);items=[('work',{},2)]
    session=SimpleNamespace(in_transaction=lambda:True,begin_nested=lambda:nullcontext())
    assert len(batch_require_nonempty(queue,items))==1


def test_batch_plan_fingerprint():
    queue=SimpleNamespace(handlers={'work':None},dispatch=lambda name,payload,**kw:name);items=[('work',{},2)]
    session=SimpleNamespace(in_transaction=lambda:True,begin_nested=lambda:nullcontext())
    assert len(batch_plan_fingerprint(queue,items))==64


def test_dispatch_batch_savepoint():
    queue=SimpleNamespace(handlers={'work':None},dispatch=lambda name,payload,**kw:name);items=[('work',{},2)]
    session=SimpleNamespace(in_transaction=lambda:True,begin_nested=lambda:nullcontext())
    assert dispatch_batch_savepoint(queue,items,session=session)==('work',)


def test_dispatch_allowed_savepoint():
    queue=SimpleNamespace(handlers={'work':None},dispatch=lambda name,payload,**kw:name);items=[('work',{},2)]
    session=SimpleNamespace(in_transaction=lambda:True,begin_nested=lambda:nullcontext())
    assert dispatch_allowed_savepoint(queue,items,session=session,allowed=['work'])==('work',)


def test_dispatch_authorized_savepoint():
    from pyweb.database import Database
    from pyweb.queue import Queue,Job
    import pytest,json
    db=Database("sqlite://")
    Job.__table__.create(db.engine)
    try:
        queue=Queue(db)
        queue.register("work",lambda payload:None)
        items=[("work",{"value":1},2)]
        with db.transaction() as session:
            with pytest.raises(PermissionError):
                dispatch_authorized_savepoint(queue,items,session=session,actor="u",authorize=lambda *a:False)
            assert Job.query(session).count()==0
            ids=dispatch_authorized_savepoint(queue,items,session=session,actor="u",authorize=lambda *a:True)
            assert len(ids)==1
            job=Job.query(session).first()
            assert job.id==ids[0] and json.loads(job.payload)=={"value":1}
    finally:db.dispose()


def test_dispatch_fingerprint_savepoint():
    queue=SimpleNamespace(handlers={'work':None},dispatch=lambda name,payload,**kw:name);items=[('work',{},2)]
    session=SimpleNamespace(in_transaction=lambda:True,begin_nested=lambda:nullcontext())
    assert dispatch_fingerprint_savepoint(queue,items,session=session,expected=batch_plan_fingerprint(queue,items))==('work',)
