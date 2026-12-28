import pytest
from pyweb import Database
from pyweb.queue import Job, Queue


def setup(tmp_path):
    db = Database(f'sqlite:///{tmp_path / "jobs.sqlite"}')
    Job.__table__.create(db.engine)
    return db, Queue(db, max_attempts=1)


def test_batch_tracks_independent_jobs(tmp_path):
    db, q = setup(tmp_path)
    seen = []
    q.register('item', seen.append)
    group = q.batch([('item', 1), ('item', 2)])
    assert q.group_status(group)['counts'] == {'pending': 2}
    assert q.once() and q.once() and not q.once()
    assert seen == [1, 2]
    assert q.group_status(group)['complete']
    with pytest.raises(ValueError,match="Invalid job group ID"):
        q.group_status("missing")
    assert q.group_status("0"*32) is None


def test_chain_failure_blocks_successor_until_retry(tmp_path):
    db, q = setup(tmp_path)
    seen = []
    def fail(value):
        raise RuntimeError('fail')
    q.register('first', fail)
    q.register('next', seen.append)
    group = q.chain([('first', 1), ('next', 2), ('next', 3)])
    assert q.group_status(group)['counts'] == {'pending': 1, 'waiting': 2}
    assert q.once() and not q.once()
    assert q.group_status(group)['has_failures']
    q.register('first', seen.append)
    with db.transaction() as session:
        first = Job.query(session).where('group_id', group).where('chain_step', 0).first().id
    assert q.retry(first)
    assert q.once() and q.once() and q.once() and not q.once()
    assert seen == [1, 2, 3]
    assert q.group_status(group)['complete']


def test_group_creation_is_atomic(tmp_path):
    db, q = setup(tmp_path)
    q.register('item', lambda _: None)
    with pytest.raises(ValueError):
        q.batch([('item', 1), ('missing', 2)])
    with pytest.raises(ValueError):
        q.chain([])
    assert q.stats() == {}
    with pytest.raises(RuntimeError), db.transaction() as session:
        q.chain([('item', 1), ('item', 2)], session=session)
        raise RuntimeError('rollback')
    assert q.stats() == {}
