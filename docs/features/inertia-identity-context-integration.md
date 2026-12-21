# Add inertia identity context integration

API module: `pyweb.inertia_request_prop_context`.

- `optional_identity(principal,fields)`: `optional_identity(None,['id']) is None`.
- `identity_with_defaults(principal,required,defaults)`: `identity_with_defaults({'id':1},['id'],{'name':'Guest'})=={'id':1,'name':'Guest'}`.
- `identity_aliases(principal,aliases)`: `identity_aliases({'user_id':1},{'user_id':'id'})=={'id':1}`.
- `identity_provider(fields,lookup)`: `identity_provider(['id'],lambda r:{'id':1})(None)=={'auth':{'user':{'id':1}}}`.
- `identity_permissions(principal,permissions,authorize)`: `identity_permissions(1,['read'],lambda u,p:p=='read')=={'read':True}`.
- `permission_props(principal,permissions,authorize)`: `permission_props(None,['read'],lambda *a:True)=={'permissions':{'read':False}}`.
- `identity_page_props(principal,fields,props=None)`: `identity_page_props({'id':1},['id'],{'title':'Home'})=={'title':'Home','auth':{'user':{'id':1}}}`.
- `identity_changed(previous,current,fields)`: `identity_changed({'id':1},{'id':2},['id'])`.
- `render_identity_page(inertia,request,component,*,principal,fields,authorize,props=None,**options)`: `render_identity_page(type('I',(),{'render':lambda s,r,c,p,**o:p})(),None,'Home',principal={'id':1},fields=['id'],authorize=lambda *a:True)=={'auth':{'user':{'id':1}}}`.
- `identity_scope_props(principal,fields,permissions,authorize,props=None)`: `identity_scope_props({'id':1},['id'],['read'],lambda *a:True)['permissions']=={'read':True}`.

CI execution required before release.
