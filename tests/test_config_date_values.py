from datetime import date
import pytest
from pyweb.config_date_values import *
D="2024-02-28"
def test_parse():
    assert date_value(D)==date(2024,2,28)
    with pytest.raises(ValueError): date_value("20240228")
def test_bounds(): assert date_bounds(D,"2024-01-01","2024-03-01")==date(2024,2,28)
def test_shift(): assert date_shift(D,1)==date(2024,2,29)
def test_distance(): assert date_distance(D,"2024-03-01")==2
def test_format(): assert date_format(date(2024,2,29))=="2024-02-29"
def test_range():
    assert date_range(D,"2024-03-01")== (date(2024,2,28),date(2024,2,29))
    with pytest.raises(ValueError): date_range(D,"2024-03-01",limit=1)
def test_clamp(): assert date_clamp(D,"2024-03-01","2024-04-01")==date(2024,3,1)
def test_fields(): assert date_fields({"start":D})=={"start":date(2024,2,28)}
def test_optional(): assert date_optional(None) is None
def test_overlap(): assert date_overlap(D,"2024-03-03","2024-03-01","2024-03-04")==2
