from contextlib import contextmanager
from pyweb.pulse_series import series

class EmptyDB:
    @contextmanager
    def transaction(self):
        yield self
    def execute(self, stmt):
        return self
    def all(self):
        return []

def test_completed_buckets():
    result=series(EmptyDB(),minutes=10,bucket_minutes=5,now=650,completed_only=True)
    assert [row["start"] for row in result]==[0,300]
    result=series(EmptyDB(),minutes=10,bucket_minutes=5,now=650)
    assert [row["start"] for row in result]==[300,600]
