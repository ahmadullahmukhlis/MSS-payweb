import pytest
from datetime import datetime
from zoneinfo import ZoneInfo
from pyweb.validation_temporal import *
a=datetime(2025,11,2,1,30,tzinfo=ZoneInfo('America/New_York'),fold=0)
b=a.replace(fold=1)
def test_contract_1():
    assert before_instant(a,b)

def test_contract_2():
    assert after_instant(b,a)

def test_contract_3():
    assert not within_seconds(a,b,3599)

def test_contract_4():
    assert within_seconds(a,b,3600)

def test_contract_5():
    assert instant_between(a,a,b)

def test_contract_6():
    with pytest.raises(ValueError):instant_between(a,b,a)

def test_contract_7():
    with pytest.raises(ValueError):date_between('2025-01-01','2025-02-01','2025-01-01')

def test_contract_8():
    assert date_between('2025-01-01','2025-01-01','2025-02-01')

def test_contract_9():
    assert not valid_instant('2025-01-01T00:00:00')

def test_contract_10():
    assert valid_instant('2025-01-01T00:00:00Z')
