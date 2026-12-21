import pytest
from pyweb import api_sparse_fieldsets as f
A=("id","name","email")
def test_header(): assert f.fieldset_header(["id","name"],A)=="id,name"
def test_union(): assert f.fieldset_union("name","id,name",A)=="name,id"
def test_intersection(): assert f.fieldset_intersection("id,name","name,email",A)=="name"
def test_difference(): assert f.fieldset_difference("id,name","name",A)=="id"
def test_require():
    assert f.fieldset_require("id,name",A,["id"])==("id","name")
    with pytest.raises(ValueError): f.fieldset_require("name",A,["id"])
def test_defaults(): assert f.fieldset_defaults("",A,["name"])==("name",)
def test_collection():
    assert f.sparse_collection([{"id":1,"email":"x"}],iter(["id"]))==[{"id":1}]
    with pytest.raises(ValueError): f.sparse_collection([{},{}],[],maximum=1)
def test_missing(): assert f.sparse_missing({"id":None},["id","name"])==("name",)
def test_identity(): assert f.sparse_with_identity({"id":1,"name":"a"},"name",A)=={"id":1,"name":"a"}
def test_document(): assert f.sparse_document({"data":[{"id":1,"email":"x"}],"total":1},"id",A)=={"data":[{"id":1}],"total":1}
