from unittest.mock import Mock
from pyweb.s3_storage import S3Storage
import pytest

@pytest.fixture
def disk():return S3Storage("bucket",client=Mock())

def test_total(disk):
    disk.size=Mock(side_effect=[2,3])
    assert disk.total_size(["a","b"])==5

def test_missing(disk):
    disk.exists=Mock(side_effect=[True,False])
    assert disk.missing_files(["a","b"])==["b"]

def test_existing(disk):
    disk.exists=Mock(side_effect=[True,False])
    assert disk.existing_files(["a","b"])==["a"]

def test_text(disk):
    disk.get_bounded=Mock(side_effect=[b"a",b"b"])
    assert disk.get_text_many(["a","b"],max_bytes=2)=={"a":"a","b":"b"}

def test_upload_urls(disk):
    disk.temporary_upload_url=Mock(side_effect=["a-url","b-url"])
    assert disk.temporary_upload_urls(["a","b"],expires=10)=={"a":"a-url","b":"b-url"}
    disk.temporary_upload_url.assert_any_call("a",expires=10,content_type=None)
    with pytest.raises(ValueError):disk.temporary_upload_urls(["a","a"])
