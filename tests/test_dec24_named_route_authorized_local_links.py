import pytest
from fastapi import FastAPI
from pyweb.routing_named_url_cache import NamedUrls

@pytest.fixture
def urls():
    app=FastAPI()
    @app.get("/items/{slug:path}",name="item")
    def item(slug:str):return slug
    return NamedUrls(app)

def test_ordered_query_pairs_and_fragment(urls):
    assert urls.query_pairs_path("item",{"slug":"tea"},[("q","a b"),("q",""),("n",0)])=="/items/tea?q=a+b&q=&n=0"
    assert urls.local_link("item",{"slug":"tea"},fragment="a/b")=="/items/tea#a%2Fb"

@pytest.mark.parametrize("value",["a?other=1","a#fragment","../private","%2e%2e/private","%5cprivate","%00","%ZZ"])
def test_route_parameter_cannot_inject_url_structure(urls,value):
    with pytest.raises(ValueError):urls.local_path("item",{"slug":value},cache=False)

def test_invalid_query_and_output_budgets(urls):
    for pairs in ([("q",True)],[("q","a\n")],[("","value")],["ab"]):
        with pytest.raises(ValueError):urls.query_pairs_path("item",{"slug":"tea"},pairs)
    with pytest.raises(ValueError):urls.local_link("item",{"slug":"tea"},fragment="long",max_chars=10)

def test_authorization_snapshot(urls):
    rows=[{"name":"item","params":{"slug":"one"},"query":[["q","original"]]},
          {"name":"item","params":{"slug":"two"}}]
    def permit(actor,name,params):
        rows[0]["query"][0][1]="modified"
        rows[1]["params"]["slug"]="changed"
        with pytest.raises(TypeError):params["slug"]="bad"
        return True
    assert urls.authorized_links(rows,actor=1,authorize=permit)==("/items/one?q=original","/items/two")
    assert urls.stats().currsize==0

def test_denial_and_batch_budget(urls):
    rows=[{"name":"item","params":{"slug":"one"}},{"name":"item","params":{"slug":"two"}}]
    with pytest.raises(PermissionError):urls.authorized_links(rows,actor=1,authorize=lambda a,n,p:p["slug"]=="one")
    with pytest.raises(ValueError):urls.authorized_links(rows,actor=1,authorize=lambda *a:True,max_total_chars=10)
    assert urls.stats().currsize==0
