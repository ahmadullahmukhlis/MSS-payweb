from pyweb.monitoring_counter_delta import *
A={"requests":10,"errors":1}
B={"requests":20,"errors":2}

def test_counter_rates():
    assert counter_rates(A,B,2)=={"errors":.5,"requests":5}

def test_counter_interval():
    assert counter_interval(A,B,start=0,end=2)["seconds"]==2

def test_counter_series():
    assert counter_series([(0,A),(2,B)])[0]["total"]==11

def test_counter_series_total():
    assert counter_series_total([(0,A),(2,B)])=={"requests":10,"errors":1}

def test_counter_series_rate():
    assert counter_series_rate([(0,A),(2,B)])["requests"]==5

def test_counter_ratio():
    assert counter_ratio(A,B,"errors","requests")==.1

def test_counter_select():
    assert counter_select(A,["errors"])=={"errors":1}

def test_counter_require_no_resets():
    assert counter_require_no_resets(A,B)["resets"]==()

def test_counter_thresholds():
    assert counter_thresholds(A,B,{"requests":9})==("requests",)

def test_counter_merge_snapshots():
    assert counter_merge_snapshots(A,A)=={"requests":20,"errors":2}
