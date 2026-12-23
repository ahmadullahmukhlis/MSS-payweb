from pyweb.content_range_validation import *
R=ByteContentRange
A=R(0,1,4)
B=R(2,3,4)

def test_range_inventory():
    assert range_inventory([B,A])==(A,B)

def test_range_coalesce():
    assert range_coalesce([A,B])==(R(0,3,4),)

def test_range_gaps():
    assert range_gaps([A])==(B,)

def test_range_covered_bytes():
    assert range_covered_bytes([A,A,B])==4

def test_range_coverage():
    assert range_coverage([A])==.5

def test_range_chunks():
    assert range_chunks(4,2)==(A,B)

def test_range_validate_parts():
    assert range_validate_parts([(B,b"cd"),(A,b"ab")])[0]==(A,b"ab")

def test_range_assemble():
    assert range_assemble([(B,b"cd"),(A,b"ab")])==b"abcd"

def test_range_assemble_digest():
    assert range_assemble_digest([(A,b"ab"),(B,b"cd")],__import__("hashlib").sha256(b"abcd").hexdigest())==b"abcd"

def test_range_resume_plan():
    assert range_resume_plan([A],chunk_size=1)==(R(2,2,4),R(3,3,4))
