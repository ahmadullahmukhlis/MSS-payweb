from unittest.mock import Mock
import pytest
from pyweb.scout import MeiliEngine

def test_document_lookup_projects_fields():
    engine=object.__new__(MeiliEngine)
    engine.index="items";engine.fields=frozenset(["id","title"])
    engine._call=Mock(return_value={"id":"a","title":"A","private":"hidden"})
    assert engine.get_document("a")=={"id":"a","title":"A"}
    engine._call.assert_called_once_with("GET","/indexes/items/documents/a",params={"fields":"id,title"})
    engine._call.return_value={"id":"b"}
    with pytest.raises(ValueError):engine.get_document("a")
    with pytest.raises(ValueError):engine.get_document("../b")
