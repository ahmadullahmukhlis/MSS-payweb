import pytest
from datetime import datetime,timezone
from pyweb.filesystem_download_metadata import DownloadMetadata
def test_metadata():
    t=datetime(2026,1,1,tzinfo=timezone.utc)
    m=DownloadMetadata(12,t,"a"*64)
    assert m.headers()["Content-Length"]=="12"
    assert m.headers()["Last-Modified"]=="Thu, 01 Jan 2026 00:00:00 GMT"
    assert m.matches_etag('"'+("a"*64)+'"')
    assert not m.matches_etag("*")
    with pytest.raises(ValueError): DownloadMetadata(-1,t,"a"*64)
    with pytest.raises(ValueError): DownloadMetadata(1,t.replace(tzinfo=None),"a"*64)
