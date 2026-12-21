import pytest
from pyweb import api_field_projection_policy as p
S={"allowed":("id","name"),"required":("id",)}
R={"id":1,"name":"a","secret":2}
def test_fields(): assert p.projection_fields(["name"],**S)==("id","name")
def test_missing(): assert p.projection_missing({"id":1},["name"],**S)==("name",)
def test_schema(): assert p.projection_schema(**S)==S
def test_apply(): assert p.projection_apply(R,["name"],S)=={"id":1,"name":"a"}
def test_collection(): assert p.projection_collection([R],[],**S)==[{"id":1}]
def test_authorized():
    assert p.projection_authorized(R,[],**S,actor=1,authorize=lambda a,k:True)=={"id":1}
    with pytest.raises(PermissionError): p.projection_authorized(R,["name"],**S,actor=1,authorize=lambda a,k:k=="id")
def test_report(): assert p.projection_report({"id":1},["name"],**S)["missing"]==("name",)
def test_intersection(): assert p.projection_intersection(S,{"allowed":["id"],"required":[]})=={"allowed":("id",),"required":("id",)}
def test_exclude():
    assert p.projection_exclude(S,["name"])["allowed"]==("id",)
    with pytest.raises(ValueError): p.projection_exclude(S,["id"])
def test_serializer(): assert p.projection_serializer(S,[])(R)=={"id":1}
