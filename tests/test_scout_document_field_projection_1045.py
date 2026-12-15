from unittest.mock import Mock
import pytest
from pyweb.scout import MeiliEngine

def test_document_projection_is_narrowed():
    engine=object.__new__(MeiliEngine)
    engine.index="items";engine.fields=frozenset(["id","title","description"])
    engine._call=Mock(return_value={"id":"a","title":"A","description":"hidden"})
    assert engine.get_document("a",fields=["id","title"])=={"id":"a","title":"A"}
    engine._call.assert_called_once_with("GET","/indexes/items/documents/a",params={"fields":"id,title"})
    with pytest.raises(ValueError):engine.get_document("a",fields=["id","secret"])
    assert engine._call.call_count==1
