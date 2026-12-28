from types import SimpleNamespace
from pyweb import Database
from pyweb.queue import Job, Queue
import pyweb.queue as queue_module


def setup(tmp_path, monkeypatch):
    clock = SimpleNamespace(now=100)
    monkeypatch.setattr(queue_module, 'time', SimpleNamespace(time=lambda: clock.now, monotonic=lambda: clock.now))
    db = Database(f'sqlite:///{tmp_path / "jobs.sqlite"}')
    Job.__table__.create(db.engine)
    return db, clock


def test_heartbeat_extends_live_attempt(tmp_path, monkeypatch):
    db, clock = setup(tmp_path, monkeypatch)
    q = Queue(db, lease_seconds=10)
    contexts = []
    def handler(data, ctx):
        contexts.append(ctx)
        assert data == {'value': 1}
        assert ctx.attempt == 1
        clock.now = 108
        assert ctx.heartbeat()
        clock.now = 113
        with db.transaction() as s:
            assert s.get(Job, ctx.job_id).lease_until == 118
    q.register('job', handler, with_context=True)
    job_id = q.dispatch('job', {'value': 1})
    assert q.once()
    assert q.stats() == {'done': 1}
    assert contexts[0].job_id == job_id
    assert not contexts[0].heartbeat()
    assert '_token' not in repr(contexts[0])


def test_expired_attempt_cannot_renew_or_complete(tmp_path, monkeypatch):
    db, clock = setup(tmp_path, monkeypatch)
    q = Queue(db, lease_seconds=10)
    old = []
    def handler(data, ctx):
        if ctx.attempt == 1:
            old.append(ctx)
            clock.now = 110
            assert not ctx.heartbeat()
        else:
            assert ctx.attempt == 2
            assert not old[0].heartbeat()
            assert ctx.heartbeat()
    q.register('job', handler, with_context=True)
    q.dispatch('job')
    assert q.once()
    assert q.stats() == {'running': 1}
    assert q.once()
    assert q.stats() == {'done': 1}


def test_legacy_registration_still_works(tmp_path, monkeypatch):
    db, clock = setup(tmp_path, monkeypatch)
    q = Queue(db)
    q.register('job', lambda data, ctx: None, with_context=True)
    seen = []
    q.register('job', seen.append)
    q.dispatch('job', 5)
    assert q.once()
    assert seen == [5]
