from pyweb.contract_scheduler_overlap import *
from datetime import datetime, timezone
def t(hour): return datetime(2026,1,1,hour,tzinfo=timezone.utc)

def test_contract_1():
    assert windows_overlap(t(1),t(3),t(2),t(4))

def test_contract_2():
    assert not windows_overlap(t(1),t(2),t(2),t(3))

def test_contract_3():
    assert not windows_overlap(t(1),t(2),t(3),t(4))

def test_contract_4():
    assert windows_overlap(t(1),t(4),t(2),t(3))

def test_contract_5():
    assert windows_overlap(t(1),t(2),t(1),t(2))
