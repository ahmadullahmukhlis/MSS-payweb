from concurrent.futures import ThreadPoolExecutor
import pytest
from sqlalchemy import update
from pyweb import Database
from pyweb.queue import Job, Queue
from pyweb.queue_callbacks import reconcile


@pytest.fixture
def setup(tmp_path):
    db=Database('sqlite:///'+str(tmp_path/'queue.sqlite'))
    Job.__table__.create(db.engine)
    queue=Queue(db,max_attempts=1)
    seen=[]
    queue.register('item',lambda payload:seen.append(('item',payload)))
    queue.register('notify',lambda payload:seen.append(('notify',payload['event'])))
    yield db,queue,seen
    db.engine.dispose()


def drain(q):
    for _ in range(30):
        if not q.once():return
    pytest.fail('Queue did not drain')


def test_success_and_finally_do_not_count_as_members(setup):
    db,q,seen=setup
    group=q.batch([('item',1),('item',2)],on_success='notify',on_failure='notify',on_finally='notify')
    assert q.group_status(group)['counts']=={'pending':2}
    assert q.group_callbacks(group)['success']['state']=='callback_waiting'
    drain(q)
    assert seen==[('item',1),('item',2),('notify','success'),('notify','finally')]
    assert q.group_status(group)['counts']=={'done':2}
    assert {k:v['state'] for k,v in q.group_callbacks(group).items()}=={'success':'done','failure':'callback_skipped','finally':'done'}
    assert reconcile(db)==0


def test_chain_failure_and_retry_records_events_before_retry(setup):
    db,q,seen=setup
    def fail(value):raise RuntimeError('fail')
    q.register('fail',fail)
    group=q.chain([('fail',1),('item',2)],on_success='notify',on_failure='notify',on_finally='notify')
    assert q.once()
    with db.transaction() as s: failed=Job.query(s).where('group_id',group).where('chain_step',0).first().id
    q.register('fail',lambda payload:seen.append(('item',payload)))
    assert q.retry(failed)
    assert q.group_callbacks(group)['failure']['state']=='pending'
    drain(q)
    assert seen==[('item',1),('item',2),('notify','success'),('notify','failure'),('notify','finally')]
    assert q.group_status(group)['complete']


def test_cancel_and_independent_callback_retry(setup):
    db,q,seen=setup
    def fail(payload):raise ValueError('error')
    q.register('fail_notify',fail)
    group=q.chain([('item',1),('item',2)],on_success='notify',on_failure='notify',on_finally='fail_notify')
    assert q.cancel_group(group)==2
    drain(q)
    assert q.group_status(group)['counts']=={'cancelled':2}
    state=q.group_callbacks(group)
    assert state['success']['state']==state['failure']['state']=='callback_skipped'
    assert state['finally']['state']=='failed'
    q.register('fail_notify',lambda payload:seen.append(('notify',payload['event'])))
    assert q.retry(state['finally']['job_id'])
    drain(q)
    assert seen==[('notify','finally')]
    assert q.cancel_group(group)==0


def test_expired_final_attempt_and_worker_restart(setup):
    db,q,seen=setup
    group=q.batch([('item',1)],on_failure='notify',on_finally='notify')
    with db.transaction() as s:
        s.execute(update(Job).where(Job.group_id==group,Job.chain_step.is_(None)).values(state='running',attempts=1,lease_until=0,lease_token='old'))
    other=Queue(db,max_attempts=1)
    other.register('item',lambda payload:pytest.fail('exhausted job must not execute again'))
    other.register('notify',q.handlers['notify'])
    drain(other)
    assert seen==[('notify','failure'),('notify','finally')]
    assert q.group_status(group)['has_failures']
    assert q.group_status(group)['counts']=={'failed':1}
    assert q.group_callbacks(group)['failure']['state']=='done'
    assert q.group_callbacks(group)['finally']['state']=='done'
    drain(other)
    assert seen==[('notify','failure'),('notify','finally')]


def test_concurrent_reconcile_promotes_only_one_job(setup):
    db,q,seen=setup
    group=q.batch([('item',1)],on_success='notify')
    assert q.once()
    with ThreadPoolExecutor(max_workers=4) as executor:
        counts=list(executor.map(lambda _:reconcile(db),range(8)))
    assert sum(counts)==1
    drain(q)
    assert seen==[('item',1),('notify','success')]
    assert q.group_callbacks(group)['success']['attempts']==1


def test_callback_registration_and_rollback_are_atomic(setup):
    db,q,seen=setup
    with pytest.raises(ValueError):q.batch([('item',1)],on_success='unknown')
    with pytest.raises(RuntimeError), db.transaction() as s:
        q.chain([('item',1)],on_finally='notify',session=s)
        raise RuntimeError('rollback')
    assert q.stats()=={}


def test_transient_failure_does_not_trigger_callbacks(setup):
    db,q,seen=setup
    q.max_attempts=2
    q.register('fail',lambda _:(_ for _ in ()).throw(RuntimeError('temporary')))
    group=q.batch([('fail',1)],on_failure='notify',on_success='notify',on_finally='notify')
    assert q.once()
    assert reconcile(db)==0
    assert all(v['state']=='callback_waiting' for v in q.group_callbacks(group).values())
    q.register('fail',q.handlers['item'])
    with db.transaction() as s:s.execute(update(Job).where(Job.group_id==group,Job.chain_step.is_(None)).values(available=0))
    drain(q)
    assert seen==[('item',1),('notify','success'),('notify','finally')]
