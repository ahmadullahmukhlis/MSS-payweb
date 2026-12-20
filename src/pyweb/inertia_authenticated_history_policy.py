from .inertia import Inertia
class PrivateInertia(Inertia):
    def __init__(self,*args,**kwargs):
        kwargs["encrypt_history"]=True
        super().__init__(*args,**kwargs)
    def render(self,request,component,props=None,**kwargs):
        kwargs["encrypt_history"]=True
        return super().render(request,component,props,**kwargs)

def history_options(*,clear=False):
    if type(clear) is not bool:
        raise ValueError("Invalid history policy")
    return {"encrypt_history":True,"clear_history":clear}

def history_flags(page):
    if not isinstance(page,dict) or any(type(page.get(k)) is not bool for k in ("encryptHistory","clearHistory")):
        raise ValueError("Invalid history metadata")
    return {"encrypted":page["encryptHistory"],"cleared":page["clearHistory"]}

def response_history(response):
    import json
    if response.headers.get("x-inertia")!="true" or response.headers.get("content-type","").split(";")[0]!="application/json":
        raise ValueError("Expected Inertia JSON page")
    return history_flags(json.loads(response.body))

def require_encrypted(response):
    if not response_history(response)["encrypted"]:
        raise AssertionError("History encryption flag missing")
    return response

def require_cleared(response):
    flags=response_history(response)
    if not flags["encrypted"] or not flags["cleared"]:
        raise AssertionError("History clear flag missing")
    return response

def render_private(inertia,request,component,props=None,*,clear=False,**options):
    return inertia.render(request,component,props,**history_options(clear=clear),**options)

def render_after_logout(inertia,request,component,props=None,**options):
    return render_private(inertia,request,component,props,clear=True,**options)

def render_authorized_private(inertia,request,component,props=None,*,authorize,clear=False,**options):
    if not callable(authorize) or authorize(request,component) is not True:
        raise PermissionError("Page denied")
    return render_private(inertia,request,component,props,clear=clear,**options)

def history_report(responses):
    from itertools import islice
    rows=tuple(islice(responses,101))
    if not 1<=len(rows)<=100:
        raise ValueError("Invalid page selection")
    flags=tuple(response_history(r) for r in rows)
    return {"pages":len(flags),"encrypted":sum(f["encrypted"] for f in flags),"cleared":sum(f["cleared"] for f in flags)}

class ClearingInertia(PrivateInertia):
    def render(self,request,component,props=None,**kwargs):
        kwargs["clear_history"]=True
        return super().render(request,component,props,**kwargs)
