from pyweb.queue_job_state_counts_by_handler import *
COUNTS={"a":{"pending":3,"failed":1},"b":{"pending":1,"failed":0}}

def test_handler_state_fraction():
    assert handler_state_fraction(COUNTS,"failed")=={"a":.25,"b":0}

def test_handler_state_distribution():
    assert handler_state_distribution(COUNTS,"pending")=={"a":.75,"b":.25}

def test_handler_failure_rates():
    assert handler_failure_rates(COUNTS)=={"a":1,"b":None}

def test_handler_backlog_change():
    assert handler_backlog_change(COUNTS,{"a":{"pending":5},"b":{"pending":1}})=={"a":2,"b":0}

def test_handler_state_thresholds():
    assert handler_state_thresholds(COUNTS,{"a":{"pending":2}})==(("a","pending",3,2),)

def test_handler_count_merge():
    assert handler_count_merge(COUNTS,COUNTS)["a"]["pending"]==6

def test_handler_count_select():
    assert handler_count_select(COUNTS,["a"],states=["failed"])=={"a":{"failed":1}}

def test_handler_state_capacity():
    assert handler_state_capacity(COUNTS,{"a":2,"b":2})["a"]=={"count":3,"remaining":0,"over":1}

def test_handler_backlog_forecast():
    assert handler_backlog_forecast(COUNTS,{"a":3,"b":0})=={"a":1,"b":None}

def test_handler_workload_report():
    assert handler_workload_report(COUNTS,{"a":5,"b":5})["states"]["pending"]==4
