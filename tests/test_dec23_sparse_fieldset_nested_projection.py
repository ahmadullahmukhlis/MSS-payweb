import pytest
from pyweb import api_sparse_fieldsets as f

def test_sparse_field_contracts():
    allowed = ["id","name","secret"]
    row = {"id":1,"name":"A","secret":"hidden","profile":{"city":"Kabul","private":1}}
    assert f.fieldset_with_required("name",allowed,["id"]) == ("id","name")
    assert f.fieldset_reject("name",allowed,["secret"]) == ("name",)
    assert f.fieldset_partition("name,secret",allowed,["name"]) == {"public":("name",),"restricted":("secret",)}
    assert f.fieldset_aliases("label",{"label":"name"},allowed) == ("name",)
    assert f.sparse_renamed_resource(row,{"id":"identity"}) == {"identity":1}
    copied = f.sparse_detached_resource(row,["profile"])
    copied["profile"]["city"] = "changed"
    assert row["profile"]["city"] == "Kabul"
    schema = {"id":True,"profile":{"city":True}}
    assert f.sparse_nested_resource(row,schema) == {"id":1,"profile":{"city":"Kabul"}}
    assert f.sparse_nested_collection([row],schema) == [{"id":1,"profile":{"city":"Kabul"}}]
    assert f.sparse_field_report({"id":1},"id,name",allowed)["missing"] == ("name",)
    assert f.sparse_document_authorized({"data":[row]},"name",allowed,lambda k:k=="name") == {"data":[{"name":"A"}]}
    with pytest.raises(PermissionError):
        f.sparse_document_authorized({"data":row},"secret",allowed,lambda k:False)
    with pytest.raises(ValueError):
        f.fieldset_reject("secret",allowed,["secret"])
    with pytest.raises(ValueError):
        f.sparse_nested_resource(row,schema,maximum_depth=1)
