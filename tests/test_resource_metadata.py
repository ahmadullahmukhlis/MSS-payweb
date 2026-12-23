from pydantic import BaseModel,Field
from sqlalchemy.orm import Mapped,mapped_column
from pyweb.database import Model
from pyweb.resource_tables import TableContract
from pyweb.resource_metadata import resource_metadata

class MetadataProduct(Model):
    __tablename__="test_metadata_product"
    id:Mapped[int]=mapped_column(primary_key=True)
    name:Mapped[str]
    active:Mapped[bool]
    internal_secret:Mapped[str]

class Create(BaseModel):
    name:str=Field(min_length=3,max_length=80)
    active:bool=True

class Update(BaseModel):
    name:str|None=None

def test_resource_metadata_is_allowlisted_and_separates_forms():
    contract=TableContract(fields=("id","name","active"),writable=("name","active"),searchable=("name",),sortable=("id","name"),filters=(("active","boolean"),))
    contract.check_model(MetadataProduct,Create,Update)
    meta=resource_metadata(MetadataProduct,contract,Create,Update)
    assert [c["key"] for c in meta["columns"]]==["id","name","active"]
    assert meta["columns"][2]["filterType"]=="boolean"
    assert meta["columns"][2]["sortable"] is False
    assert meta["createSchema"][0]["minLength"]==3
    assert meta["createSchema"][0]["maxLength"]==80
    assert meta["createSchema"][0]["required"] is True
    assert meta["createSchema"][1]["type"]=="checkbox"
    assert len(meta["updateSchema"])==1
    assert meta["updateSchema"][0]["required"] is False
    assert "internal_secret" not in str(meta)
