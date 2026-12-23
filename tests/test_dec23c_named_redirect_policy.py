from pyweb.core_router_redirect_named import *
from types import SimpleNamespace
class App:
    def url_path_for(self,name,**kw): return "/items/"+str(kw.get("id",1))
def request(): return SimpleNamespace(app=App())

def test_redirect_status():
    assert redirect_status(303)==303

def test_redirect_local_path():
    assert redirect_local_path("/items/1")=="/items/1"

def test_redirect_parameters():
    assert redirect_parameters({"id":1})=={"id":1}

def test_redirect_named_path():
    assert redirect_named_path(request(),"item",parameters={"id":2})=="/items/2"

def test_redirect_query():
    assert redirect_query("/items",{"q":"a b"})=="/items?q=a+b"

def test_redirect_named_query():
    assert redirect_named_query(request(),"item",query={"q":1}).headers["location"]=="/items/1?q=1"

def test_redirect_named_authorized():
    assert redirect_named_authorized(request(),"item",actor="u",authorize=lambda *a:True).status_code==303

def test_redirect_after_write():
    assert redirect_after_write(request(),"item").status_code==303

def test_redirect_preserve_method():
    assert redirect_preserve_method(request(),"item").status_code==307

def test_redirect_fragment():
    assert redirect_fragment("/items","a b")=="/items#a%20b"
