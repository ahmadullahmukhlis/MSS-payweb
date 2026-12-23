from pyweb.core_router_nested_resources import *
from types import SimpleNamespace
def endpoint(): pass
C=SimpleNamespace(index=endpoint,store=endpoint,show=endpoint,update=endpoint,destroy=endpoint,partial_update=endpoint)
class R:
    def __init__(self): self.routes=[]
    def add_api_route(self,path,endpoint,*,methods,name): self.routes.append(SimpleNamespace(path=path,methods=set(methods),name=name))

def test_nested_resource_prefix():
    assert nested_resource_prefix("/users/posts","user_id")=="/users/{user_id}/posts"

def test_nested_resource_actions():
    assert nested_resource_actions(C,only=["show"])=={"show":("GET","/{id}")}

def test_nested_resource_plan():
    assert nested_resource_plan("/users/posts",C,parent_parameter="uid",name="posts",only=["show"])[0]["path"]=="/users/{uid}/posts/{id}"

def test_nested_resource_collisions():
    assert nested_resource_collisions(R(),[])==()

def test_register_nested_checked():
    assert len(register_nested_checked(R(),"/users/posts",C,parent_parameter="uid",name="posts",only=["index"]).routes)==1

def test_nested_readonly():
    assert len(nested_readonly(R(),"/users/posts",C,parent_parameter="uid",name="posts").routes)==2

def test_nested_collection_only():
    assert len(nested_collection_only(R(),"/users/posts",C,parent_parameter="uid",name="posts").routes)==2

def test_nested_resource_names():
    assert nested_resource_names("/users/posts",C,parent_parameter="uid",name="posts",only=["show"])==("posts.show",)

def test_nested_resource_paths():
    assert nested_resource_paths("/users/posts",C,parent_parameter="uid",name="posts",only=["show"])["show"].endswith("/{id}")

def test_nested_resource_require_actions():
    assert nested_resource_require_actions(C,["show"])==("show",)
