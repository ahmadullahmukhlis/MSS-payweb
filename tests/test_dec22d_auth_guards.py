from pyweb.auth_guards import *

def test_feature_1():
    P=Principal(1,{'email':'a','private':'hidden'})
    M=AuthManager().register('api',CallbackGuard(lambda _:P)).register('web',CallbackGuard(lambda _:P))
    assert principal_field_policy(['email'])==('email',)

def test_feature_2():
    P=Principal(1,{'email':'a','private':'hidden'})
    M=AuthManager().register('api',CallbackGuard(lambda _:P)).register('web',CallbackGuard(lambda _:P))
    assert principal_project(P,['email'])=={'id':1,'email':'a'}

def test_feature_3():
    P=Principal(1,{'email':'a','private':'hidden'})
    M=AuthManager().register('api',CallbackGuard(lambda _:P)).register('web',CallbackGuard(lambda _:P))
    assert principal_required_fields(P,['email'])['email']=='a'

def test_feature_4():
    P=Principal(1,{'email':'a','private':'hidden'})
    M=AuthManager().register('api',CallbackGuard(lambda _:P)).register('web',CallbackGuard(lambda _:P))
    assert principal_field_dependency(M,['email'])(None)=={'id':1,'email':'a'}

def test_feature_5():
    P=Principal(1,{'email':'a','private':'hidden'})
    M=AuthManager().register('api',CallbackGuard(lambda _:P)).register('web',CallbackGuard(lambda _:P))
    assert principal_checked_dependency(M,['email'])(None)['id']==1

def test_feature_6():
    P=Principal(1,{'email':'a','private':'hidden'})
    M=AuthManager().register('api',CallbackGuard(lambda _:P)).register('web',CallbackGuard(lambda _:P))
    assert principal_policy_dependency(M,['email'],lambda *_:True)(None)['email']=='a'

def test_feature_7():
    P=Principal(1,{'email':'a','private':'hidden'})
    M=AuthManager().register('api',CallbackGuard(lambda _:P)).register('web',CallbackGuard(lambda _:P))
    assert principal_agreement(M,None,'api','web').id==1

def test_feature_8():
    P=Principal(1,{'email':'a','private':'hidden'})
    M=AuthManager().register('api',CallbackGuard(lambda _:P)).register('web',CallbackGuard(lambda _:P))
    assert principal_agreement_project(M,None,['email'],'api','web')['id']==1

def test_feature_9():
    P=Principal(1,{'email':'a','private':'hidden'})
    M=AuthManager().register('api',CallbackGuard(lambda _:P)).register('web',CallbackGuard(lambda _:P))
    assert principal_optional_project(M,['email'])(None)['id']==1

def test_feature_10():
    P=Principal(1,{'email':'a','private':'hidden'})
    M=AuthManager().register('api',CallbackGuard(lambda _:P)).register('web',CallbackGuard(lambda _:P))
    assert principal_private_response(P,['email']).headers['cache-control']=='no-store'
