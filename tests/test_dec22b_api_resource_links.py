import pytest
from pyweb.api_resource_links import *
O="https://example.invalid";L={"self":O+"/a"}
def test_segments():
    with pytest.raises(ValueError):resource_path_segments([".."])
def test_url():assert resource_url(O,["a b"])==O+"/a%20b"
def test_contract():assert resource_link_contract(O,{"self":["a"]})==L
def test_authorized():assert resource_authorized_links(L,actor=1,authorize=lambda *_:False)=={}
def test_required():
    with pytest.raises(ValueError):resource_link_required(L,["self"],actor=1,authorize=lambda *_:False)
def test_action():assert resource_action_link(O,"users",1,"edit")==O+"/users/1/edit"
def test_response():assert resource_link_response({},L,actor=1,authorize=lambda *_:True).headers["cache-control"]=="no-store"
def test_changes():assert resource_link_changes(L,{})["removed"]==("self",)
def test_digest():assert len(resource_link_digest(L))==64
def test_confirm():assert resource_link_confirm(L,resource_link_digest(L))==L
