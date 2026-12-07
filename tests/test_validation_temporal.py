from pyweb.validation_temporal import *
A="2025-01-01"
B="2025-01-02"
X="2025-01-01T00:00:00Z"
Y="2025-01-01T00:00:01Z"
def test_date():assert valid_date(A) and not valid_date("bad")
def test_instant():assert valid_instant(X) and not valid_instant(A)
def test_before():assert before_date(A,B)
def test_after():assert after_date(B,A)
def test_between():assert date_between(A,A,B)
def test_before_time():assert before_instant(X,Y)
def test_after_time():assert after_instant(Y,X)
def test_between_time():assert instant_between(X,X,Y)
def test_age():assert minimum_age("2000-01-01",A,25)
def test_weekday():assert weekday_allowed(A,[2])
def test_span():assert max_span(A,B,1)
def test_tolerance():assert within_seconds(X,Y,1)
