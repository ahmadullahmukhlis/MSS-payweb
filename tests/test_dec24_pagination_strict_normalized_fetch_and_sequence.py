import pytest
from pyweb.pagination_resource_contract import (
    checked_resource,page_identity_contract,page_authorized_resource,page_sequence_metadata,
    page_sequence_identities,page_resource_json,
)
POLICY=dict(total=2,page=1,size=2)
URL="/products"

def test_normalized_fetch_and_metadata():
    seen=[]
    def fetch(user,offset,size):
        seen.append((user,offset,size,type(size)))
        return 3,[{"id":3}]
    report=page_authorized_resource(fetch,lambda u,r:r,lambda u:True,1,page="2",size="2",url=URL)
    assert seen==[(1,2,2,int)]
    assert report["meta"]["current_page"]==2 and report["data"]==[{"id":3}]

def test_async_callbacks_are_not_returned_as_values():
    async def callback(row):return row
    with pytest.raises(TypeError):
        checked_resource([1,2],**POLICY,url=URL,serialize=callback)
    with pytest.raises(TypeError):page_identity_contract([1,2],callback,**POLICY)

def test_unhashable_and_duplicate_identities():
    for callback in (lambda v:[v],lambda v:1,lambda v:None):
        with pytest.raises(ValueError):page_identity_contract([1,2],callback,**POLICY)

def test_sequence_rejects_missing_metadata_and_invalid_identity():
    with pytest.raises(ValueError):page_sequence_metadata({"meta":{},"data":[]})
    page=checked_resource([1,2],**POLICY,url=URL,serialize=lambda v:v)
    with pytest.raises(ValueError):page_sequence_identities([page],lambda v:[v])

def test_bounded_strict_json_output():
    with pytest.raises(ValueError):
        page_resource_json([1,2],**POLICY,url=URL,serialize=lambda v:{1:v})
    with pytest.raises(ValueError):
        page_resource_json([1,2],**POLICY,url=URL,serialize=str,maximum_bytes=10)
