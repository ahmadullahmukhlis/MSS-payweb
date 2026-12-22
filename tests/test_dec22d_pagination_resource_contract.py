from pyweb.pagination_resource_contract import *

def test_feature_1():
    resources=[checked_resource([1,2],total=3,page=1,size=2,url='/items',serialize=lambda x:x),checked_resource([3],total=3,page=2,size=2,url='/items',serialize=lambda x:x)]
    assert page_sequence_metadata(resources[0])==(3,1,2)

def test_feature_2():
    resources=[checked_resource([1,2],total=3,page=1,size=2,url='/items',serialize=lambda x:x),checked_resource([3],total=3,page=2,size=2,url='/items',serialize=lambda x:x)]
    assert len(page_sequence_validate(resources))==2

def test_feature_3():
    resources=[checked_resource([1,2],total=3,page=1,size=2,url='/items',serialize=lambda x:x),checked_resource([3],total=3,page=2,size=2,url='/items',serialize=lambda x:x)]
    assert page_sequence_items(resources)==(1,2,3)

def test_feature_4():
    resources=[checked_resource([1,2],total=3,page=1,size=2,url='/items',serialize=lambda x:x),checked_resource([3],total=3,page=2,size=2,url='/items',serialize=lambda x:x)]
    assert page_sequence_identities(resources,lambda x:x)==(1,2,3)

def test_feature_5():
    resources=[checked_resource([1,2],total=3,page=1,size=2,url='/items',serialize=lambda x:x),checked_resource([3],total=3,page=2,size=2,url='/items',serialize=lambda x:x)]
    assert page_sequence_complete(resources)

def test_feature_6():
    resources=[checked_resource([1,2],total=3,page=1,size=2,url='/items',serialize=lambda x:x),checked_resource([3],total=3,page=2,size=2,url='/items',serialize=lambda x:x)]
    assert page_sequence_bounds(resources)==(1,3)

def test_feature_7():
    resources=[checked_resource([1,2],total=3,page=1,size=2,url='/items',serialize=lambda x:x),checked_resource([3],total=3,page=2,size=2,url='/items',serialize=lambda x:x)]
    assert page_sequence_missing(resources[:1])=={'before':0,'after':1}

def test_feature_8():
    resources=[checked_resource([1,2],total=3,page=1,size=2,url='/items',serialize=lambda x:x),checked_resource([3],total=3,page=2,size=2,url='/items',serialize=lambda x:x)]
    assert page_sequence_report(resources,lambda x:x)['items']==3

def test_feature_9():
    resources=[checked_resource([1,2],total=3,page=1,size=2,url='/items',serialize=lambda x:x),checked_resource([3],total=3,page=2,size=2,url='/items',serialize=lambda x:x)]
    assert page_sequence_export(resources,lambda x:x)==(1,2,3)

def test_feature_10():
    resources=[checked_resource([1,2],total=3,page=1,size=2,url='/items',serialize=lambda x:x),checked_resource([3],total=3,page=2,size=2,url='/items',serialize=lambda x:x)]
    assert page_sequence_compare(resources,resources,lambda x:x)['retained']=={1,2,3}
