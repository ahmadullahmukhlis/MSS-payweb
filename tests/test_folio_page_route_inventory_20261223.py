
import pytest
from pyweb.page_routes import (page_parameters,page_catalog,page_by_name,require_page,static_pages,dynamic_pages,pages_under,page_path,named_page_path,page_inventory)

def test_page_inventory(tmp_path):
    (tmp_path/"index.html").write_text("Home")
    (tmp_path/"users").mkdir()
    (tmp_path/"users"/"[id].html").write_text("User")
    name="pages.users.[id]"
    page=require_page(tmp_path,name)
    assert page_parameters(page)==("id",)
    assert page_catalog(tmp_path)[name]["path"]=="/users/{id}"
    assert page_by_name(tmp_path,"missing") is None
    assert len(static_pages(tmp_path))==1
    assert dynamic_pages(tmp_path)==(page,)
    assert pages_under(tmp_path,"/users")== (page,)
    assert page_path(page,id="Ali Khan")=="/users/Ali%20Khan"
    assert named_page_path(tmp_path,name,id="1")=="/users/1"
    assert page_inventory(tmp_path)["dynamic"]==1
    with pytest.raises(ValueError):
        page_path(page,id="../bad")
    with pytest.raises(KeyError):
        require_page(tmp_path,"missing")
