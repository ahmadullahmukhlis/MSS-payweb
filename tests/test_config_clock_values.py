from pyweb.config_clock_values import *
from datetime import time

def test_case_1():
    assert clock_minutes('23:59')==1439

def test_case_2():
    assert clock_format(65)=='01:05'

def test_case_3():
    assert clock_time(65)==time(1,5)

def test_case_4():
    assert clock_from_time(time(1,5))==65

def test_case_5():
    assert clock_shift('23:59',2)==1

def test_case_6():
    assert clock_distance('23:00','01:00')==120

def test_case_7():
    assert clock_contains('23:00','01:00','00:30')

def test_case_8():
    assert clock_slots('23:00','01:00',60)==(1380,0)

def test_case_9():
    assert clock_midpoint('23:00','01:00')==0

def test_case_10():
    assert clock_fields({'open':'08:00'})=={'open':480}
