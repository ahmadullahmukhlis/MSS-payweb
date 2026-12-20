import pytest
from pyweb.content_range_validation import ByteContentRange

def test_range():
    assert ByteContentRange(0, 9, 20).length == 10
    assert ByteContentRange(0, 9, 20).header() == "bytes 0-9/20"
    assert ByteContentRange.parse("bytes 0-9/20") == ByteContentRange(0, 9, 20)
    with pytest.raises(ValueError): ByteContentRange(0, 20, 20)
    with pytest.raises(ValueError): ByteContentRange.parse("items 0-9/20")
