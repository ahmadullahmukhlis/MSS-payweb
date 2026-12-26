from contextlib import contextmanager
from types import SimpleNamespace
from pyweb.queue import Queue
from pyweb.horizon_failed_job_removal import forget_failed_jobs

def test_callback_cannot_change_removal_count():
    ids=[1]
    queue=object.__new__(Queue)
    class Session:
        def execute(self,statement):
            return SimpleNamespace(all=lambda:[(1,"job")],rowcount=1)
    @contextmanager
    def transaction():yield Session()
    queue.db=SimpleNamespace(transaction=transaction)
    def authorize(*args):
        ids.append(2)
        return True
    assert forget_failed_jobs(queue,"owner",ids,authorize)=={"removed":1}
    assert ids==[1,2]
