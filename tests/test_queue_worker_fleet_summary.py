from sqlalchemy import update

from pyweb import Database
from pyweb.queue_supervision import Worker, WorkerRegistry


def test_worker_summary_counts_all_rows_including_stale_and_stopped(tmp_path):
    db = Database('sqlite:///' + str(tmp_path / 'workers.db'))
    Worker.__table__.create(db.engine)
    registry = WorkerRegistry(db)
    try:
        assert registry.summary()['total'] == 0
        for i in range(105):
            registry.start(f'{i:032x}')
        registry.poll(f'{1:032x}')
        registry.pause(f'{2:032x}')
        assert registry.poll(f'{2:032x}') is False
        registry.stop(f'{3:032x}')
        with db.transaction() as session:
            session.execute(update(Worker).where(Worker.id == f'{4:032x}').values(expires=0))
        assert len(registry.listing()) == 100
        assert registry.summary() == {
            'total': 105, 'active': 103,
            'states': {'idle': 101, 'busy': 1, 'paused': 1, 'stale': 1, 'stopped': 1},
        }
    finally:
        db.engine.dispose()
