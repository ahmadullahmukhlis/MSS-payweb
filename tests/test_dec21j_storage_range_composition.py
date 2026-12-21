import hashlib
from io import BytesIO
class S:
    def open_read(self,name):return BytesIO(b'abcdef')

from pyweb.storage_bounded_range_reader import merge_ranges, range_intersection, range_complement, range_coverage, range_content_header, range_read_response, range_read_joined, range_verify_digest, range_read_verified, range_batch_report

def test_merge_ranges():
    s=S()
    assert merge_ranges([(0,1),(2,3)])==((0,3),)


def test_range_intersection():
    s=S()
    assert range_intersection((0,3),(2,5))==(2,3)


def test_range_complement():
    s=S()
    assert range_complement(6,[(2,3)])==((0,1),(4,5))


def test_range_coverage():
    s=S()
    assert range_coverage(6,[(2,3)])==2


def test_range_content_header():
    s=S()
    assert range_content_header(6,1,2)=='bytes 1-2/6'


def test_range_read_response():
    s=S()
    assert range_read_response(s,'x',1,2,actor=1,authorize=lambda *a:True).body==b'bc'


def test_range_read_joined():
    s=S()
    assert range_read_joined(s,'x',[(0,0),(2,2)])==b'ac'


def test_range_verify_digest():
    s=S()
    assert range_verify_digest(s,'x',0,0,hashlib.sha256(b'a').hexdigest())


def test_range_read_verified():
    s=S()
    assert range_read_verified(s,'x',0,0,hashlib.sha256(b'a').hexdigest())==b'a'


def test_range_batch_report():
    s=S()
    assert range_batch_report(6,[(0,1),(1,2)])['covered']==3
