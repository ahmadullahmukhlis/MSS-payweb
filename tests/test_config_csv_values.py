import pytest
from pyweb.config_csv_values import *
def test_values(): assert csv_values('a,"b,c"')==("a","b,c")
def test_format(): assert csv_values(csv_format(["a","b,c",""]))==("a","b,c","")
def test_count(): assert csv_count("a,b")==2
def test_unique(): assert csv_unique("a,b,a")==("a","b")
def test_contains(): assert csv_contains("a,b","b")
def test_required():
    with pytest.raises(ValueError): csv_required("a,")
def test_exact():
    with pytest.raises(ValueError): csv_exact("a,b",1)
def test_integer(): assert csv_integer_values("1,-2")== (1,-2)
def test_merge(): assert csv_merge("a","b")=="a,b"
def test_fields(): assert csv_fields({"x":"a,b"})=={"x":("a","b")}
