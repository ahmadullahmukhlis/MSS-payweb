import pytest
from pyweb.horizon_worker_history import history_worker_rank
def test_rank():
    rows=[dict(worker=c*32,minutes=60,attempts=2,counts=dict(done=d,failed=2-d,retried=0),average_runtime_ms=10+d) for c,d in [('a',2),('b',1)]]
    assert history_worker_rank(rows,metric="failed")==("b"*32,"a"*32)
    assert history_worker_rank(rows,metric="success_rate")==("a"*32,"b"*32)
    with pytest.raises(ValueError):history_worker_rank(rows,metric="unknown")
