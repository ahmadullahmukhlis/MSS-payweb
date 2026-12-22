import pytest
from sqlalchemy import column,select
from pyweb.orm_query_range_filters import *
C=column("age");B=range_bounds(1,5)
def test_bounds():
    with pytest.raises(ValueError):range_bounds(2,1)
def test_predicate():assert "age" in str(range_predicate(C,1,5))
def test_filter():assert "WHERE" in str(range_filter(select(C),{"age":C},"age",1,5))
def test_contract():assert range_contract({"age":int})=={"age":int}
def test_typed():assert "WHERE" in str(range_typed_filters(select(C),{"age":C},{"age":B},{"age":int}))
def test_contains():assert range_contains(B,5)
def test_intersect():assert range_intersection(B,range_bounds(4,6))==range_bounds(4,5)
def test_overlap():assert "IS NULL" in str(range_overlap_filter(select(C),column("start"),column("end"),1,5))
def test_any():assert " OR " in str(range_filter_any(select(C),C,[B,range_bounds(7,9)]))
def test_subset():
    with pytest.raises(PermissionError):range_require_subset(B,range_bounds(2,5))
