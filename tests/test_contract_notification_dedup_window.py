from pyweb.contract_notification_dedup_window import *
import pytest

def reject(fn):
    with pytest.raises(ValueError):
        fn()
    return True

def test_contract_1():
    assert deduplication_slot(0,60)==0

def test_contract_2():
    assert deduplication_slot(59,60)==0

def test_contract_3():
    assert deduplication_slot(60,60)==1

def test_contract_4():
    assert deduplication_slot(69,60,origin=10)==0

def test_contract_5():
    assert reject(lambda:deduplication_slot(0,0))
