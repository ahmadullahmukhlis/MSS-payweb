import pytest
from pyweb.filesystem import Storage
from pyweb.storage_atomic_json_document import JsonDocuments

def test_documents(tmp_path):
    docs=JsonDocuments(Storage(tmp_path),max_bytes=20)
    docs.put("record.json",{"id":1})
    assert docs.get("record.json")=={"id":1}
    with pytest.raises(ValueError):docs.put("record.json",{"data":"x"*30})
    assert docs.get("record.json")=={"id":1}
