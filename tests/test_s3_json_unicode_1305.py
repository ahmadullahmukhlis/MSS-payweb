from unittest.mock import Mock
import pytest
from pyweb.s3_storage import S3Storage

def test_s3_json_unicode():
    disk=S3Storage("bucket",client=Mock())
    disk.get_text=Mock(return_value=r'{"name":"\ud800"}')
    with pytest.raises(ValueError):disk.get_json("data")
    disk.get_text.return_value=r'["\ud83d\ude00"]'
    assert disk.get_json("data")==["😀"]
