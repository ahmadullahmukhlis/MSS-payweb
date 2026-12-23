from pyweb.resource_responses import *
from pydantic import BaseModel
from pyweb.resources import Resource
class S(BaseModel):
    id:int
class R(Resource):
    schema=S
def response(): return ResourceResponse(R)

def test_bounded_payload():
    assert response().bounded_payload({"x":1}).status_code==200

def test_cursor_page_response():
    assert response().cursor_page_response({"data":[{"id":1}],"per_page":2,"has_more":False,"next_cursor":None}).status_code==200

def test_localized_payload():
    assert response().localized_payload({},"en-US").headers["content-language"]=="en-US"

def test_downloadable_payload():
    assert "attachment" in response().downloadable_payload({},"a.json").headers["content-disposition"]

def test_head_payload():
    assert response().head_payload({"a":1}).body==b""

def test_private_problem():
    assert response().private_problem(400,"Bad").headers["cache-control"]=="private, no-store"

def test_created_local():
    assert response().created_local({"id":1},"/items/1").status_code==201

def test_empty_collection_response():
    assert response().empty_collection_response().status_code==200

def test_private_conditional_payload():
    assert response().private_conditional_payload({},"GET",{}).headers["cache-control"]=="private, no-store"

def test_content_location_payload():
    assert response().content_location_payload({},"/items").headers["content-location"]=="/items"
