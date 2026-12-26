from types import SimpleNamespace
from contextlib import contextmanager
from pyweb.queue_job_payload_inspection import inspect_job

def test_anonymous_inspection_skips_database():
    def transaction():raise AssertionError("No anonymous lookup")
    queue=SimpleNamespace(db=SimpleNamespace(transaction=transaction))
    assert inspect_job(queue,1,actor=None,authorize=lambda *args:True) is None

def test_only_explicit_authorization():
    row=SimpleNamespace(id=1,name="a",state="pending",attempts=0,available=100,payload='{"id":1}')
    @contextmanager
    def transaction():yield SimpleNamespace(get=lambda *args:row)
    queue=SimpleNamespace(db=SimpleNamespace(transaction=transaction))
    assert inspect_job(queue,1,actor="owner",authorize=lambda *args:1) is None
    assert inspect_job(queue,1,actor="owner",authorize=lambda *args:True,include_payload=True)["payload"]=={"id":1}
