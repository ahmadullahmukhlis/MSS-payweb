import pytest
from pyweb import http_range as r
B=r.ByteRange

def test_resumable_download_ranges():
    assert r.range_adjacent(B(0,2),B(3,4))
    assert r.range_merge(B(0,2),B(2,4))==B(0,4)
    assert r.normalize_ranges([B(3,4),B(0,2),B(8,9)])==(B(0,4),B(8,9))
    assert r.missing_ranges([B(0,4),B(8,9)],12)==(B(5,7),B(10,11))
    assert r.range_coverage([B(0,4),B(2,6)],10)==7
    assert r.range_complete([B(0,2),B(3,9)],10)
    assert r.range_for_offset(10,8,4)==B(8,9)
    assert r.range_for_offset(10,10,4) is None
    assert r.range_transfer_plan(10,4)==(B(0,3),B(4,7),B(8,9))
    assert r.validate_range_response("bytes 0-3/10",B(0,3),10,4)==B(0,3)
    assert r.range_resume_plan([B(0,2),B(7,9)],12,2)==(B(3,4),B(5,6),B(10,11))
    with pytest.raises(ValueError): r.range_merge(B(0,1),B(3,4))
    with pytest.raises(ValueError): r.range_transfer_plan(100,1,maximum=10)
    with pytest.raises(ValueError): r.validate_range_response("bytes 0-3/10",B(0,3),10,3)
