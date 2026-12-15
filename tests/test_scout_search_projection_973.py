from unittest.mock import Mock
import pytest
from pyweb.scout import MeiliEngine

def test_per_query_projection_cannot_widen_catalog():
    engine=object.__new__(MeiliEngine)
    engine.index="records"
    engine.fields=frozenset(("id","title","description"))
    engine._call=Mock(return_value={"hits":[{"id":"a","title":"hello","description":"private detail","secret":"no"}]})
    assert engine.search("hello",fields=["id","title"])==[{"id":"a","title":"hello"}]
    assert engine._call.call_args.kwargs["json"]["attributesToRetrieve"]==["id","title"]
    for fields in (["id","secret"],["title"],["id","id"],"id"):
        with pytest.raises(ValueError):engine.search("hello",fields=fields)
    assert engine._call.call_count==1
    assert engine.search("hello")==[{"id":"a","title":"hello","description":"private detail"}]
