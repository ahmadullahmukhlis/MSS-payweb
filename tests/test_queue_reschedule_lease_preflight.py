from types import SimpleNamespace
from contextlib import contextmanager
from pyweb.queue_pending_reschedule import eligible_for_schedule,reschedule

def test_leased_jobs_are_not_eligible():
    row=SimpleNamespace(state="pending",group_id=None,lease_until=100,lease_token="lease")
    assert not eligible_for_schedule(row)
    class Session:
        def get(self,*args):return row
        def execute(self,*args):raise AssertionError("must not update leased row")
    @contextmanager
    def transaction():yield Session()
    queue=SimpleNamespace(db=SimpleNamespace(transaction=transaction))
    assert reschedule(queue,1,200,actor="owner",authorize=lambda *args:True) is False
    row.lease_token=None
    row.lease_until=None
    assert eligible_for_schedule(row)
    assert reschedule(queue,1,200,actor=None,authorize=lambda *args:True) is False
