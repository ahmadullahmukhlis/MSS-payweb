import pytest
from sqlalchemy import ForeignKey,JSON
from sqlalchemy.orm import Mapped,mapped_column,relationship
from pyweb.database import Model
from pyweb import orm_resource_conditional as api
class Parent(Model):
    __tablename__="resource_conditional_admission_parent"
    __hidden__=("private",)
    id:Mapped[int]=mapped_column(primary_key=True)
    private:Mapped[str]
    data:Mapped[dict]=mapped_column(JSON)
    children:Mapped[list["Child"]]=relationship(lambda: Child)
class Child(Model):
    __tablename__="resource_conditional_admission_child"
    id:Mapped[int]=mapped_column(primary_key=True)
    parent_id:Mapped[int]=mapped_column(ForeignKey("resource_conditional_admission_parent.id"))
def test_reserved_aliases_cannot_reintroduce_private_fields():
    row=Parent(id=1,private="secret")
    for key in ("private","password","id","children"):
        with pytest.raises(ValueError):api.computed(row,["id"],{key:lambda _:pytest.fail("callback")})
def test_callback_inventory_preflight():
    row=Parent(id=1)
    async def invalid(_):pass
    with pytest.raises(ValueError):api.computed(row,["id"],{"ok":lambda _:pytest.fail("callback"),"bad":invalid})
def test_loaded_selection_validated():
    row=Parent(id=1)
    with pytest.raises(ValueError):api.when_loaded(row,[[]])
    with pytest.raises(ValueError):api.when(row,["unknown"],False)
def test_computed_inputs_isolated():
    row=Parent(id=1,data={"items":[1]})
    def change(data):data["data"]["items"].append(2);return len(data["data"]["items"])
    result=api.computed(row,["data"],{"count":change,"original":lambda d:len(d["data"]["items"])})
    assert result=={"data":{"items":[1]},"count":2,"original":1}
def test_when_relationship_loaded():
    row=Parent(id=1)
    assert api.when_relationship_loaded(row,"children",fields=["id"])=={}
    row.children=[Child(id=3,parent_id=1)]
    assert api.when_relationship_loaded(row,"children",fields=["id"])=={"children":[{"id":3}]}


def test_conditional_resource_relationship_target_is_local():
    from sqlalchemy import inspect
    assert inspect(Parent).relationships["children"].mapper.class_ is Child


def test_all_collected_pyweb_model_mappers_configure():
    # Run with full test discovery (pytest -k test_all_collected_pyweb_model_mappers_configure).
    # A broken mapping in any imported PyWeb fixture must fail here, rather
    # than being mistaken for unrelated billing or authentication failures.
    Model.registry.configure(cascade=True)
    assert all(mapper.configured for mapper in Model.registry.mappers)
