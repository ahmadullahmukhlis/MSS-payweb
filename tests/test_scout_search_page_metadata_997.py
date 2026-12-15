from unittest.mock import Mock
import pytest
from pyweb.scout import MeiliEngine

def test_search_page_metadata_and_projection():
    engine=object.__new__(MeiliEngine)
    engine.index="items";engine.fields=frozenset(["id","title"])
    engine._call=Mock(return_value={"hits":[{"id":"a","title":"A","secret":"no"}],"estimatedTotalHits":8})
    assert engine.search_page("a",limit=2,offset=2,fields=["id"])=={"hits":[{"id":"a"}],"limit":2,"offset":2,"estimated_total":8}
    engine._call.return_value={"hits":[],"estimatedTotalHits":True}
    with pytest.raises(ValueError):engine.search_page("a")
    assert engine.search("a")==[]
