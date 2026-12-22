import pytest
from pyweb.api_error_collection import *
E=[FieldError("a","invalid","Bad")]
C={"en":{"invalid":"Invalid"},"ps":{"invalid":"ناسم"}}
def test_catalog():assert error_translation_catalog(C)==C
def test_localized():assert error_localized(E,C,"ps")[0].message=="ناسم"
def test_fields():assert error_public_fields(E,[])==()
def test_codes():assert error_public_codes(E,["invalid"])==tuple(E)
def test_aliases():assert error_field_aliases(E,{"a":"b"})[0].field=="b"
def test_budget():
    with pytest.raises(ValueError):error_json_document(E,max_bytes=1)
def test_response():assert error_json_response(E).status_code==422
def test_localized_response():assert "ناسم" in error_localized_response(E,C,"ps").body.decode()
def test_pydantic():
    from pydantic import BaseModel,ValidationError
    class M(BaseModel):a:int
    with pytest.raises(ValidationError) as e:M(a="secret")
    assert error_from_pydantic(e.value,{})[0].message=="Invalid value"
def test_coverage():assert error_catalog_coverage(E,C,"fr")==("invalid",)
