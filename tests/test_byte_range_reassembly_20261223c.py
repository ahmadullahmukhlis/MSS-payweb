import pytest
from pyweb import content_range_validation as m
R=m.ByteContentRange
@pytest.fixture
def a():return (R(0,1,6),R(2,3,6),R(5,5,6))

def test_range_inventory(a):
    assert m.range_inventory(reversed(a))==a

def test_merge_ranges(a):
    assert m.merge_ranges(a)==(R(0,3,6),R(5,5,6))

def test_range_gaps(a):
    assert m.range_gaps(a)==(R(4,4,6),)

def test_range_coverage(a):
    assert m.range_covered_bytes(a)==5
    assert m.range_coverage(a)==5/6

def test_range_report(a):
    assert m.range_report(a)['missing']==1

def test_require_disjoint(a):
    with pytest.raises(ValueError):m.require_disjoint([a[0],a[0]])

def test_require_complete_ranges(a):
    with pytest.raises(ValueError):m.require_complete_ranges(a)

def test_plan_ranges(a):
    assert m.plan_ranges(5,2)[-1]==R(4,4,5)

def test_assemble_ranges(a):
    assert m.assemble_ranges([(R(2,3,4),b'cd'),(R(0,1,4),b'ab')])==b'abcd'

def test_verified_assembly(a):
    import hashlib
    assert m.verified_assembly([(R(0,1,2),b'ab')],hashlib.sha256(b'ab').hexdigest())==b'ab'
