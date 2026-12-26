import pytest
from pyweb.config_file_mode_values import *
def test_value():
    assert mode_value("0o640")==0o640
    with pytest.raises(ValueError): mode_value("4755")
def test_format(): assert mode_format(0o640)=="640"
def test_owner(): assert mode_owner("640")==6
def test_group(): assert mode_group("640")==4
def test_other(): assert mode_other("641")==1
def test_compose(): assert mode_compose(6,4,0)==0o640
def test_mask(): assert mode_mask("666","027")==0o640
def test_allows(): assert mode_allows("640","400")
def test_max():
    with pytest.raises(ValueError): mode_require_max("644","640")
def test_fields(): assert mode_fields({"file":"600"})=={"file":0o600}
