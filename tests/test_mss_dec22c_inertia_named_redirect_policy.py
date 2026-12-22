from pyweb import inertia_route_redirect_adapter as m
from types import SimpleNamespace
import pytest
request=SimpleNamespace(app=SimpleNamespace(url_path_for=lambda name,**p:'/users/'+str(p.get('id',1))))
policy={'show':{'parameters':['id'],'query':['tab']}}
class Inertia:
    def redirect(self,request,target):return target
    def location(self,request,target):return target

def test_redirect_policy():
    assert m.redirect_policy(policy)['show']['parameters']==('id',)

def test_redirect_policy_rule():
    assert m.redirect_policy_rule(policy,'show')['query']==('tab',)

def test_redirect_policy_arguments():
    assert m.redirect_policy_arguments(policy,'show',{'id':1},[('tab','info')])==({'id':1},(('tab','info'),))

def test_redirect_policy_target():
    assert m.redirect_policy_target(request,policy,'show',{'id':2},query=[('tab','info')])=='/users/2?tab=info'

def test_redirect_policy_redirect():
    assert m.redirect_policy_redirect(Inertia(),request,policy,'show',{'id':1})=='/users/1'

def test_redirect_policy_location():
    assert m.redirect_policy_location(Inertia(),request,policy,'show',{'id':1})=='/users/1'

def test_redirect_policy_authorized():
    assert m.redirect_policy_authorized(Inertia(),request,policy,'show',{'id':1},actor='u',authorize=lambda *a:True)=='/users/1'

def test_redirect_policy_digest():
    assert len(m.redirect_policy_digest(policy))==64

def test_redirect_policy_require_digest():
    assert m.redirect_policy_require_digest(policy,m.redirect_policy_digest(policy))==m.redirect_policy(policy)

def test_redirect_policy_require_response():
    assert m.redirect_policy_require_response(SimpleNamespace(status_code=303,headers={'location':'/users/1'}),request,policy,'show',{'id':1})['status']==303

def test_denied_query():
    with pytest.raises(PermissionError):
        m.redirect_policy_target(request,policy,'show',{'id':1},query=[('next','https://bad.example')])
