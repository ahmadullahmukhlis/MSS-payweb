from itertools import repeat
import pytest
from pyweb.ecosystem_readiness import _groups, schema_report, readiness_router

@pytest.mark.parametrize("groups", ["paddle", [], ["paddle","paddle"], [None], [[]]])
def test_invalid_groups(groups):
    with pytest.raises(ValueError):
        _groups(groups)

def test_bounded_generator():
    with pytest.raises(ValueError):
        _groups(repeat("paddle"))

def test_valid_generator():
    assert _groups(iter(["paddle","spark"])) == ("paddle","spark")

def test_router_validates_before_database_access():
    with pytest.raises(ValueError):
        readiness_router(None, "paddle")

def test_report_validates_before_database_access():
    with pytest.raises(ValueError):
        schema_report(None, [None])
