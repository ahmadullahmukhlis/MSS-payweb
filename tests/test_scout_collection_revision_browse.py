import pytest
from pyweb.scout_collection_engine import CollectionEngine


def index():
    engine=CollectionEngine("items",fields=["id","title","owner"],searchable=["title"])
    engine.index_documents([{"id":str(i),"title":"Tea","owner":i%2} for i in range(1,7)])
    return engine


def test_browse_order():
    e=index();p=e.browse(limit=2)
    assert [r["id"] for r in p["data"]]==["1","2"]
    assert p["next_after"]=="2"


def test_browse_projection_and_filters():
    assert index().browse(fields=["id"],filters={"owner":0})["data"]==[{"id":"2"},{"id":"4"},{"id":"6"}]


def test_revision_resume():
    e=index();p=e.browse(limit=2)
    q=e.browse(after=p["next_after"],revision=p["revision"],limit=2)
    assert [r["id"] for r in q["data"]]==["3","4"]


def test_stale_revision():
    e=index();p=e.browse(limit=1);e.delete("2")
    with pytest.raises(RuntimeError):e.browse(after=p["next_after"],revision=p["revision"])


def test_pages():
    assert len(list(index().browse_pages(limit=2)))==3


def test_page_budget():
    with pytest.raises(ValueError):list(index().browse_pages(limit=1,maximum_pages=1))


def test_collect_budget():
    with pytest.raises(ValueError):index().collect_documents(maximum=5)
    assert len(index().collect_documents(maximum=6))==6


def test_batch_read_order_projection():
    result=index().get_documents(["3","1","absent"],fields=["id"])
    assert list(result)==["3","1"] and result["3"]=={"id":"3"}


def test_batch_require_all():
    with pytest.raises(LookupError):index().get_documents(["1","absent"],require_all=True)


def test_invalid_batch_and_revision():
    e=index()
    with pytest.raises(ValueError):e.get_documents(["1","1"])
    with pytest.raises(ValueError):e.browse(revision=True)
