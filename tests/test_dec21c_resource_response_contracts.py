from pyweb.resource_responses import ResourceResponse
from pyweb.resources import Resource
from pydantic import BaseModel
class Public(BaseModel):
    id:int
class PublicResource(Resource):
    schema=Public
class Query:
    def page(self,*,page,per_page):
        return {'data':[{'id':1}],'total':1,'page':page,'per_page':per_page,'last_page':1}

def test_item_response():
    response=ResourceResponse(PublicResource)
    assert response.item_response({'id':1}).body==b'{"id":1}'

def test_one_response():
    response=ResourceResponse(PublicResource)
    assert response.one_response({'id':1},status=201).status_code==201

def test_collection_response():
    response=ResourceResponse(PublicResource)
    assert response.collection_response([{'id':1}]).body==b'{"data":[{"id":1}]}'

def test_paginated_response():
    response=ResourceResponse(PublicResource)
    assert response.paginated_response(Query()).status_code==200

def test_one_if_present():
    response=ResourceResponse(PublicResource)
    assert response.one_if_present(None).status_code==404

def test_collection_with_count():
    response=ResourceResponse(PublicResource)
    assert b'"count":1' in response.collection_with_count([{'id':1}]).body

def test_validation_problem():
    response=ResourceResponse(PublicResource)
    assert response.validation_problem({'id':['Invalid']}).status_code==422

def test_private_payload():
    response=ResourceResponse(PublicResource)
    assert response.private_payload({'data':[]}).headers['cache-control']=='private, no-store'

def test_with_etag():
    response=ResourceResponse(PublicResource)
    assert response.with_etag({'data':[]}).headers['etag'].startswith('"')

def test_conditional_payload():
    response=ResourceResponse(PublicResource)
    assert response.conditional_payload({'data':[]},'GET',{'If-None-Match':'*'}).status_code==304
