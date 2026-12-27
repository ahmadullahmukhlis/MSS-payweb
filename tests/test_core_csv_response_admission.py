import pytest
from pyweb.http_csv_client import validate_csv_length
def test_missing():assert validate_csv_length([],3)==3
def test_valid():assert validate_csv_length(["3"],3)==3
def test_duplicate():
    with pytest.raises(ValueError):validate_csv_length(["3","3"],3)
def test_invalid():
    with pytest.raises(ValueError):validate_csv_length(["+3"],3)
def test_mismatch():
    with pytest.raises(ValueError):validate_csv_length(["4"],3)
