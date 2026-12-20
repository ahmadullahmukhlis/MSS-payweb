from pyweb.queue_latency_summary import latency_percentiles

def test_percentiles():
    assert latency_percentiles(range(1,101))=={50:50,95:95,99:99}
    assert latency_percentiles([])=={50:None,95:None,99:None}
