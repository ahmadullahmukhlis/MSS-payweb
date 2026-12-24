import pytest
from pyweb.scout_collection_engine import CollectionEngine

def engine():
    e=CollectionEngine("products",fields=["id","name","active","category","stock"],searchable=["name"])
    e.index_documents([
        {"id":"a","name":"apple apple","active":True,"category":"fruit","stock":1},
        {"id":"b","name":"apple","active":True,"category":"fruit","stock":0},
        {"id":"c","name":"apple apple apple","active":False,"category":"fruit","stock":1},
        {"id":"d","name":"apple","active":1,"category":None},
        {"id":"e","name":"apple","active":True},
    ])
    return e

def test_filter_before_rank_and_page():
    e=engine()
    result=e.search_page("apple",filters={"active":True,"category":"fruit"},fields=["id"],limit=1,offset=1)
    assert result=={"hits":[{"id":"b"}],"limit":1,"offset":1,"estimated_total":2}
    assert e.search("apple",filters={"active":True,"category":"fruit"},fields=["id"])==[{"id":"a"},{"id":"b"}]

def test_strict_boolean_and_null():
    e=engine()
    assert e.search("apple",filters={"active":1},fields=["id"])==[{"id":"d"}]
    assert e.search("apple",filters={"category":None},fields=["id"])==[{"id":"d"}]
    assert e.search("apple",filters={"stock":0},fields=["id"])==[{"id":"b"}]

@pytest.mark.parametrize("filters",[{"unknown":1},{"stock":[]},{"stock":float("nan")},{"stock":2**63},{"category":"x"*4097},[]])
def test_invalid_filters(filters):
    with pytest.raises(ValueError):
        engine().search("apple",filters=filters)

def test_no_matches_and_default_compatibility():
    e=engine()
    assert e.search_page("apple",filters={"category":"missing"})["estimated_total"]==0
    assert e.search_page("apple")["estimated_total"]==5
    assert e.search("apple",fields=["id"])[0]=={"id":"c"}
