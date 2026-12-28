import pytest
from itertools import repeat
from sqlalchemy.orm import Mapped,mapped_column
from pyweb.database import Model
from pyweb import orm_resource_fieldsets as m

class Row(Model):
    __tablename__="fieldset_policy_acceptance"
    id:Mapped[int]=mapped_column(primary_key=True)
    name:Mapped[str]
    private:Mapped[str]
    __hidden__=("private",)

def test_denied_unloaded_field_not_read():
    row=Row(id=1)
    assert m.authorized_fields(row,["id","name"],actor=1,authorize=lambda a,r,k:k=="id")=={"id":1}

def test_bounded_inventory():
    for allowed in (repeat("id"),None,{"id":1}):
        with pytest.raises(ValueError):m.parse_fields("id",allowed)

def test_alias_does_not_create_sensitive_or_prototype_key():
    row=Row(id=1)
    for alias in ("__proto__","password_hash","private"):
        with pytest.raises(ValueError):m.alias_fields(row,["id"],{"id":alias})

def test_required_authorization_gate():
    row=Row(id=1,name="name")
    with pytest.raises(PermissionError):m.authorized_fieldset_document(row,"name",allowed=["id","name"],defaults=[],required=["id"],actor=1,authorize=lambda a,r,k:k=="name")

def test_authorized_document_and_hidden_field():
    row=Row(id=1,name="name",private="hidden")
    report=m.authorized_fieldset_document(row,"name,private",allowed=["id","name","private"],defaults=[],required=["id"],aliases={"name":"label"},actor=1,authorize=lambda *_:True)
    assert report=={"data":{"id":1,"label":"name"}}
