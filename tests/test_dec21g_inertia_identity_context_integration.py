from pyweb.inertia_request_prop_context import optional_identity, identity_with_defaults, identity_aliases, identity_provider, identity_permissions, permission_props, identity_page_props, identity_changed, render_identity_page, identity_scope_props

def test_optional_identity():
    assert optional_identity(None,['id']) is None


def test_identity_with_defaults():
    assert identity_with_defaults({'id':1},['id'],{'name':'Guest'})=={'id':1,'name':'Guest'}


def test_identity_aliases():
    assert identity_aliases({'user_id':1},{'user_id':'id'})=={'id':1}


def test_identity_provider():
    assert identity_provider(['id'],lambda r:{'id':1})(None)=={'auth':{'user':{'id':1}}}


def test_identity_permissions():
    assert identity_permissions(1,['read'],lambda u,p:p=='read')=={'read':True}


def test_permission_props():
    assert permission_props(None,['read'],lambda *a:True)=={'permissions':{'read':False}}


def test_identity_page_props():
    assert identity_page_props({'id':1},['id'],{'title':'Home'})=={'title':'Home','auth':{'user':{'id':1}}}


def test_identity_changed():
    assert identity_changed({'id':1},{'id':2},['id'])


def test_render_identity_page():
    assert render_identity_page(type('I',(),{'render':lambda s,r,c,p,**o:p})(),None,'Home',principal={'id':1},fields=['id'],authorize=lambda *a:True)=={'auth':{'user':{'id':1}}}


def test_identity_scope_props():
    assert identity_scope_props({'id':1},['id'],['read'],lambda *a:True)['permissions']=={'read':True}
