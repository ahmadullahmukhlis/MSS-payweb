import pytest
from pyweb.mongo_store import Documents
from pyweb.mongo_query import Query
from pyweb.mongo_projection import projected_page

@pytest.mark.parametrize("bad",[True,-1,2**53,"1",1.5,None])
def test_reject_invalid_stored_versions(bad):
    store=Documents(None,"a",fields=["title"])
    with pytest.raises(ValueError):
        store._public({"_id":"a:one","version":bad,"title":"ok"})

def test_public_rejects_foreign_identity_and_nested_scalar():
    store=Documents(None,"a",fields=["title"])
    for row in ({"_id":"b:one","version":0},{"_id":"a:../one","version":0},{"_id":"a:one","version":0,"title":{"secret":1}},{"_id":"a:one","version":0,"title":float("inf")}):
        with pytest.raises(ValueError):store._public(row)
    assert store._public({"_id":"a:one","version":0,"title":"ok","private":"hidden"})=={"id":"one","version":0,"title":"ok"}

def test_filtered_projection_checks_stored_contract():
    mongomock=pytest.importorskip("mongomock")
    collection=mongomock.MongoClient().demo.records
    store=Documents(collection,"a",fields=["title","note"])
    store.create({"title":"ok","note":"secret"},identity="one")
    assert projected_page(Query(store),["title"])["data"]==[{"id":"one","version":0,"title":"ok"}]
    collection.update_one({"_id":"a:one"},{"$set":{"version":True}})
    with pytest.raises(ValueError):projected_page(Query(store),["title"])
