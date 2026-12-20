from io import StringIO
from pyweb.cli_queue_dashboard import stats_table, workers_table, timestamp

def test_queue_statistics():
    stream=StringIO()
    stats_table({"pending":5,"failed":2},stream=stream,color_mode=False)
    result=stream.getvalue()
    assert "Queue statistics" in result
    assert "pending" in result and "failed" in result
    assert "\x1b[" not in result

def test_worker_dashboard():
    stream=StringIO()
    workers_table([{"id":"worker-1","state":"idle","pause_requested":False,"last_seen":0}],stream=stream,color_mode=False)
    result=stream.getvalue()
    assert "worker-1" in result and "idle" in result
    assert "1970-01-01" in result
    assert timestamp(None)=="-"

def test_empty_workers():
    stream=StringIO()
    workers_table([],stream=stream,color_mode=False)
    assert "No records found." in stream.getvalue()
