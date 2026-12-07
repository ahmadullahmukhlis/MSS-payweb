import pytest
from pyweb import Database
from pyweb.queue import Job, Queue


@pytest.fixture
def queue(tmp_path):
    db=Database(f'sqlite:///{tmp_path / "cancel.sqlite"}')
    Job.__table__.create(db.engine)
    return Queue(db,max_attempts=1)


def test_cancel_pending_and_waiting(queue):
    seen=[]
    queue.register('step',seen.append)
    group=queue.chain([('step',1),('step',2)])
    unrelated=queue.batch([('step',3)])
    assert queue.cancel_group(group)==2
    status=queue.group_status(group)
    assert status['counts']=={'cancelled':2}
    assert status['cancelled']==2 and status['finished'] and not status['complete']
    assert queue.cancel_group(group)==0
    assert queue.once() and not queue.once()
    assert seen==[3] and queue.group_status(unrelated)['complete']


def test_running_attempt_loses_lease_and_does_not_activate_chain(queue):
    seen=[]
    group=None
    def first(data,ctx):
        seen.append(data)
        assert ctx.heartbeat()
        assert queue.cancel_group(group)==2
        assert not ctx.heartbeat()
    queue.register('first',first,with_context=True)
    queue.register('next',seen.append)
    group=queue.chain([('first',1),('next',2)])
    assert queue.once() and not queue.once()
    assert seen==[1]
    assert queue.group_status(group)['counts']=={'cancelled':2}


def test_cancel_failed_preserves_completed_and_disallows_retry(queue):
    queue.register('ok',lambda _:None)
    def fail(_):raise RuntimeError('fail')
    queue.register('fail',fail)
    group=queue.chain([('ok',None),('fail',None),('ok',None)])
    assert queue.once() and queue.once()
    with queue.db.transaction() as s:
        failed=Job.query(s).where('group_id',group).where('state','failed').first().id
    assert queue.cancel_group(group)==2
    assert not queue.retry(failed)
    assert queue.group_status(group)['counts']=={'done':1,'cancelled':2}
    assert not queue.once()


def test_invalid_group(queue):
    for group in (None,'','*','../bad'):
        with pytest.raises(ValueError):queue.cancel_group(group)
    assert queue.cancel_group('a'*32)==0
