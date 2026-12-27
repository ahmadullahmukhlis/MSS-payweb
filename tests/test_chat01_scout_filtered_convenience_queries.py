from unittest.mock import Mock
from pyweb.scout import MeiliEngine
from pyweb.scout_query_options import Filter, Sort

def test_convenience_options():
    engine=object.__new__(MeiliEngine)
    engine.search=Mock(return_value=[{"id":"a"}])
    engine.search_page=Mock(return_value={"estimated_total":1})
    filters=(Filter("price",">",10),)
    sort=(Sort("price"),)
    assert engine.search_ids("item",filters=filters,sort=sort)==("a",)
    engine.search.assert_called_with("item",limit=20,offset=0,fields=["id"],filters=filters,sort=sort)
    assert engine.search_first("item",filters=filters,sort=sort)=={"id":"a"}
    engine.search.assert_called_with("item",limit=1,fields=None,filters=filters,sort=sort)
    assert engine.search_count_estimate("item",filters=filters)==1
    engine.search_page.assert_called_with("item",limit=1,fields=["id"],filters=filters)
    assert engine.search_exists("item",filters=filters)
    engine.search.assert_called_with("item",limit=1,fields=["id"],filters=filters,sort=())
    assert len(engine.search_batches(["a","b"],filters=filters,sort=sort))==2
    engine.search.assert_called_with("b",limit=20,fields=None,filters=filters,sort=sort)
