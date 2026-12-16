from unittest.mock import Mock
import pytest
from pyweb.s3_storage import S3Storage

@pytest.fixture
def disk():return S3Storage("bucket",client=Mock())

@pytest.mark.parametrize("method,delegate,result",[
 ("exists_many","exists",True),("metadata_many","metadata",{"size":1}),
 ("checksum_many","checksum","a"*64),("temporary_urls","temporary_url","https://example.com"),
])
def test_batch_inspection(disk,method,delegate,result):
    setattr(disk,delegate,Mock(return_value=result))
    assert getattr(disk,method)(["a","b"])=={"a":result,"b":result}
    with pytest.raises(ValueError):getattr(disk,method)(["a","a"])
    assert getattr(disk,delegate).call_count==2

def test_batch_read_budget(disk):
    disk.get_bounded=Mock(side_effect=[b"x",b"y"])
    assert disk.get_many(["a","b"],max_bytes=2)=={"a":b"x","b":b"y"}
    assert disk.get_bounded.call_args_list[1].kwargs["max_bytes"]==1
