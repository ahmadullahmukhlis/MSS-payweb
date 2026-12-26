from unittest.mock import Mock
import pytest
from pyweb.scout import MeiliEngine
from pyweb.scout_query_options import Filter as F,Sort,field_catalog,query_options

def engine():
    e=object.__new__(MeiliEngine)
    e.index="products";e.fields=frozenset({"id","name","price","active"})
    e.filterable=field_catalog(e.fields,["price","name","active"])
    e.sortable=field_catalog(e.fields,["price"])
    e._call=Mock(return_value={"hits":[{"id":"a","name":"A","private":42}],"estimatedTotalHits":1})
    return e

def test_unfiltered_compatibility():
    e=engine()
    assert e.search("A")==[{"id":"a","name":"A"}]
    assert "filter" not in e._call.call_args.kwargs["json"]

def test_and_or_filter():
    e=engine()
    e.search("A",filters=[F("active","=",True),[F("price",">=",10),F("name","=","A")]])
    assert e._call.call_args.kwargs["json"]["filter"]==["active = true",["price >= 10",'name = "A"']]

def test_sort_and_page():
    e=engine()
    assert e.search_page("A",fields=["id"],sort=[Sort("price","desc")])["hits"]==[{"id":"a"}]
    assert e._call.call_args.kwargs["json"]["sort"]==["price:desc"]

def test_unary():
    e=engine()
    e.search("A",filters=[F("price","IS NULL"),F("name","EXISTS")])
    assert e._call.call_args.kwargs["json"]["filter"]==["price IS NULL","name EXISTS"]

def test_injection_rejected():
    e=engine()
    for item in (F("name","=",'a" OR price > 0'),F("name","=","a\\b"),F("price","OR",1),F("private","=",1)):
        with pytest.raises(ValueError):e.search("A",filters=[item])
    e._call.assert_not_called()

def test_numeric_strictness():
    e=engine()
    for item in (F("price",">",True),F("price","=",float("nan")),F("price","=",2**53),F("price","<","10")):
        with pytest.raises(ValueError):e.search("A",filters=[item])
    e._call.assert_not_called()

def test_catalog():
    for fields in (["unknown"],["price","price"],["bad-field"]):
        with pytest.raises(ValueError):field_catalog({"price","bad-field"},fields)

def test_sort_admission():
    e=engine()
    for sort in ([Sort("name")],[Sort("price"),Sort("price")],[Sort("price","random")]):
        with pytest.raises(ValueError):e.search("A",sort=sort)
    e._call.assert_not_called()

def test_complexity_limits():
    e=engine()
    for filters in ([F("price","=",1)]*21,[[]],[[F("price","=",1)]*10]*6):
        with pytest.raises(ValueError):e.search("A",filters=filters)

def test_default_catalog_deny():
    e=engine();del e.filterable
    with pytest.raises(ValueError):e.search("A",filters=[F("price","=",1)])
    e._call.assert_not_called()
