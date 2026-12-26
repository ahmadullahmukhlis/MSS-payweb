from datetime import date
import pytest
from pyweb.config_month_values import *
def test_value():
    assert month_value("2024-02")==date(2024,2,1)
    with pytest.raises(ValueError): month_value("2024-2")
def test_shift(): assert month_shift("2024-12",1)=="2025-01"
def test_distance(): assert month_distance("2024-12","2025-02")==2
def test_start(): assert month_start("2024-02")==date(2024,2,1)
def test_end(): assert month_end("2024-02")==date(2024,2,29)
def test_days(): assert month_days("2023-02")==28
def test_contains(): assert month_contains("2024-02",date(2024,2,29))
def test_range(): assert month_range("2024-12","2025-02")==("2024-12","2025-01")
def test_quarter(): assert month_quarter("2024-10")==4
def test_fields(): assert month_fields({"a":"2024-02"})=={"a":date(2024,2,1)}
