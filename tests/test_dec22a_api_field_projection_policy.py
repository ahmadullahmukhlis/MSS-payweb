import pytest
from types import SimpleNamespace as N
from starlette.datastructures import QueryParams
from pyweb.api_field_projection_policy import *
C=projection_transform_schema(projection_schema(allowed=["id","name"],required=["id"]),{"name":str.upper})
def allow(*_):return True
def test_schema():
    with pytest.raises(ValueError):projection_transform_schema(C["schema"],{"secret":str})
def test_fields():
    with pytest.raises(PermissionError):projection_public_fields(C,["name"],actor=1,authorize=lambda a,k:k=="id")
def test_record():assert projection_transform_record({"id":1,"name":"a","secret":"x"},["name"],C,actor=1,authorize=allow)=={"id":1,"name":"A"}
def test_collection():assert len(projection_transform_collection([{"id":1}],[],C,actor=1,authorize=allow))==1
def test_bytes():
    with pytest.raises(ValueError):projection_json_bytes("long",maximum=1)
def test_response():assert projection_response({"id":1},[],C,actor=1,authorize=allow).headers["cache-control"]=="no-store"
def test_collection_response():assert projection_collection_response([{"id":1}],[],C,actor=1,authorize=allow).body==b'{"data":[{"id":1}]}'
def test_query():assert projection_query_fields(N(query_params=QueryParams("fields=name")),C["schema"])==("id","name")
def test_dependency():
    from fastapi import HTTPException
    with pytest.raises(HTTPException):projection_contract_dependency(C,allow,lambda:None)(None,None)
def test_report():assert projection_transform_report(C)["transformed"]==("name",)
