import pytest
from datetime import datetime,timezone
from pyweb.scheduler_clock_window_policy import within_window as check,windowed_task
def t(h,m=0):return datetime(2026,1,1,h,m,tzinfo=timezone.utc)
def inside(h,m=0,**kw):return check(t(h,m),start_hour=8,end_hour=10,**kw)

def test_contract_1():
    assert inside(8)

def test_contract_2():
    assert not inside(10)

def test_contract_3():
    assert not inside(8,29,start_minute=30)

def test_contract_4():
    assert inside(8,30,start_minute=30)

def test_contract_5():
    assert inside(10,29,end_minute=30)

def test_contract_6():
    assert not inside(10,30,end_minute=30)

def test_contract_7():
    assert inside(4,0,zone='Asia/Kabul')

def test_contract_8():
    assert check(t(23),start_hour=22,end_hour=6)

def test_contract_9():
    assert windowed_task(lambda:7,start_hour=8,end_hour=10,clock=lambda:t(9))()==7

def test_contract_10():
    with pytest.raises(ValueError):windowed_task(lambda:None,start_hour=8,end_hour=8)
