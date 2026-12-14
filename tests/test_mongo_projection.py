import pytest
from pyweb.mongo_store import Documents
from pyweb.mongo_query import Query
from pyweb.mongo_projection import projected_page
def test_projection_keeps_scope_and_excludes_other_fields():
    mongo=pytest.importorskip("mongomock")
    c=mongo.MongoClient().db.items
    a=Documents(c,"a",fields=["title","note"])
    b=Documents(c,"b",fields=["title","note"])
    a.create({"title":"A","note":"private"},identity="one")
    b.create({"title":"B","note":"foreign"},identity="one")
    assert projected_page(Query(a),["title"])=={"data":[{"id":"one","version":0,"title":"A"}],"next_after":None}
    with pytest.raises(ValueError):projected_page(Query(a),["tenant"])
