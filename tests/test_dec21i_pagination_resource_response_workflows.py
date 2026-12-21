from pyweb.pagination_resource_contract import expected_page_rows, checked_page_items, page_identity_contract, page_resource_with_identity, page_resource_json, page_resource_response, page_resource_private_response, page_resource_empty, page_resource_report, page_resource_factory

def test_expected_page_rows():
    opts={'total':1,'page':1,'size':10,'url':'/items','serialize':lambda v:v}
    assert expected_page_rows(21,3,10)==1


def test_checked_page_items():
    opts={'total':1,'page':1,'size':10,'url':'/items','serialize':lambda v:v}
    assert checked_page_items([1],total=21,page=3,size=10)==(1,)


def test_page_identity_contract():
    opts={'total':1,'page':1,'size':10,'url':'/items','serialize':lambda v:v}
    assert page_identity_contract([1],lambda v:v,total=1,page=1,size=10)==(1,)


def test_page_resource_with_identity():
    opts={'total':1,'page':1,'size':10,'url':'/items','serialize':lambda v:v}
    assert page_resource_with_identity([1],identity=lambda v:v,total=1,page=1,size=10,url='/items',serialize=lambda v:v)['data']==[1]


def test_page_resource_json():
    opts={'total':1,'page':1,'size':10,'url':'/items','serialize':lambda v:v}
    assert b'"data":[1]' in page_resource_json([1],**opts)


def test_page_resource_response():
    opts={'total':1,'page':1,'size':10,'url':'/items','serialize':lambda v:v}
    assert page_resource_response([1],**opts).status_code==200


def test_page_resource_private_response():
    opts={'total':1,'page':1,'size':10,'url':'/items','serialize':lambda v:v}
    assert page_resource_private_response([1],**opts).headers['cache-control']=='no-store'


def test_page_resource_empty():
    opts={'total':1,'page':1,'size':10,'url':'/items','serialize':lambda v:v}
    assert page_resource_empty(url='/items')['data']==[]


def test_page_resource_report():
    opts={'total':1,'page':1,'size':10,'url':'/items','serialize':lambda v:v}
    assert page_resource_report([1],total=1,page=1,size=10)['has_more'] is False


def test_page_resource_factory():
    opts={'total':1,'page':1,'size':10,'url':'/items','serialize':lambda v:v}
    assert page_resource_factory(size=10,url='/items',serialize=lambda v:v)([1],1,1)['data']==[1]
