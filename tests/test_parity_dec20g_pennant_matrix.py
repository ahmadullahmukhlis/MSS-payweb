import pytest
from pyweb.pennant_matrix import matrix_summary

def test_matrix_summary():
    assert matrix_summary({"a":{"checkout":True},"b":{"checkout":{"enabled":False,"reason":"assignment"}}})=={"checkout":{"enabled":1,"disabled":1}}
    with pytest.raises(ValueError):matrix_summary({"a":{"checkout":True},"b":{"other":False}})
