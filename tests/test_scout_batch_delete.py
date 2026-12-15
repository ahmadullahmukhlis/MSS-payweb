from unittest.mock import Mock
import pytest
from pyweb.scout import MeiliEngine

def test_delete_batch_uses_configured_index():
    engine=object.__new__(MeiliEngine);engine.index="records"
    engine._call=Mock(return_value={"taskUid":7})
    assert engine.delete_documents(["a","b"])==7
    engine._call.assert_called_once_with("POST","/indexes/records/documents/delete-batch",json=["a","b"])

@pytest.mark.parametrize("ids",[[],["a","a"],["../other"],"abc",["a"]*501])
def test_invalid_batch_never_calls_provider(ids):
    engine=object.__new__(MeiliEngine);engine._call=Mock()
    with pytest.raises(ValueError):engine.delete_documents(ids)
    engine._call.assert_not_called()
