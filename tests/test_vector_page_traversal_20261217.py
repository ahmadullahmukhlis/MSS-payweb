import pytest
from pyweb import ai_vector_record_pagination as m
from unittest.mock import patch
def page(items,next_cursor=None):return {"items":[{"id":i,"characters":n} for i,n in items],"next_cursor":next_cursor}
def args():return {"actor":"a","authorize":lambda a,c,p:True}

def test_page_ids():
    assert m.page_ids(page([("a",1)]))==("a",)

def test_page_characters():
    assert m.page_characters(page([("a",3),("b",2)]))==5

def test_page_summary():
    assert m.page_summary(page([("a",3)],"a"))["has_more"]

def test_validate_page():
    with pytest.raises(ValueError):
        m.validate_page(page([("b",2),("a",1)]))

def test_iter_record_pages():
    with patch.object(m,"record_page",side_effect=[page([("a",1)],"a"),page([("b",2)])]):assert len(list(m.iter_record_pages(None,"c",**args())))==2

def test_collect_records():
    with patch.object(m,"record_page",return_value=page([("a",1)],"a")):assert m.collect_records(None,"c",max_pages=1,**args())["next_cursor"]=="a"

def test_record_ids():
    with patch.object(m,"record_page",return_value=page([("a",1)])):assert m.record_ids(None,"c",**args())["ids"]==("a",)

def test_record_inventory_summary():
    with patch.object(m,"record_page",return_value=page([("a",1)])):assert m.record_inventory_summary(None,"c",**args())["count"]==1

def test_largest_records():
    with patch.object(m,"record_page",return_value=page([("a",1),("b",3)])):assert m.largest_records(None,"c",top=1,**args())["items"][0]["id"]=="b"

def test_filter_record_lengths():
    with patch.object(m,"record_page",return_value=page([("a",1),("b",3)])):assert m.filter_record_lengths(None,"c",minimum=2,**args())["items"][0]["id"]=="b"
