import io
import pytest
from pyweb import storage_bounded_range_reader as m
class Store:
    def open_read(self,name): return io.BytesIO(b'abcdefgh')
s=Store()

def test_range_plan_many():
    assert len(m.range_plan_many(8,[(0,1),(4,5)]))==2

def test_range_require_disjoint():
    assert m.range_require_disjoint([(4,5),(0,1)])==((0,1),(4,5))

def test_range_collect_snapshot():
    assert m.range_collect_snapshot(s,'x',[(0,1),(4,5)])==(b'ab',b'ef')

def test_range_authorized_snapshot():
    assert m.range_authorized_snapshot(s,'x',[(0,1)],actor=1,authorize=lambda *v:True)==(b'ab',)

def test_range_snapshot_manifest():
    assert m.range_snapshot_manifest(s,'x',[(0,1)])[0]['bytes']==2

def test_range_require_full_coverage():
    assert m.range_require_full_coverage(8,[(0,3),(4,7)])==((0,3),(4,7))

def test_range_reassemble():
    assert m.range_reassemble(s,'x',[(4,7),(0,3)],size=8)==b'abcdefgh'

def test_range_split_plan():
    assert m.range_split_plan(8,chunk_size=3)==((0,2),(3,5),(6,7))

def test_range_snapshot_verified():
    assert m.range_snapshot_verified(s,'x',[(0,1)],[__import__('hashlib').sha256(b'ab').hexdigest()])==(b'ab',)

def test_range_plan_overhead():
    assert m.range_plan_overhead(8,[(0,2),(2,3)])['duplicate_bytes']==1

def test_overlap_denied():
    with pytest.raises(ValueError): m.range_require_disjoint([(0,2),(2,3)])
