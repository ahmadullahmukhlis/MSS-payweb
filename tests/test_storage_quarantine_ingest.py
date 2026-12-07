import io
import pytest
from pyweb.storage_quarantine_ingest import ingest

def test_scan():
    class Storage:
        def put(self,key,data): self.saved=(key,data)
    storage=Storage()
    assert ingest(io.BytesIO(b"abc"),storage,"file",lambda p:True)["bytes"]==3
    assert storage.saved==("file",b"abc")
    with pytest.raises(PermissionError): ingest(io.BytesIO(b"x"),storage,"file",lambda p:False)
    with pytest.raises(ValueError): ingest(io.BytesIO(b"abc"),storage,"file",lambda p:True,max_bytes=2)
