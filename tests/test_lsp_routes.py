import pytest
from pyweb.lsp_routes import RouteLanguageService,index

def test_literal_routes_without_importing():
    source='raise RuntimeError("never execute")\n@app.get("/items")\ndef items(): pass\n@app.get("/items")\ndef other(): pass\n'
    result=index(source)
    assert [r["handler"] for r in result["routes"]]==["items","other"]
    assert result["diagnostics"][0]["message"].startswith("Duplicate")
    assert index("def broken(")["diagnostics"]

def test_workspace_completion(tmp_path):
    svc=RouteLanguageService(tmp_path)
    uri=(tmp_path/"routes.py").as_uri()
    assert not svc.open(uri,'@router.get("/orders/{id}")\ndef show(): pass')
    assert svc.completion("/orders")[0]["label"]=="/orders/{id}"
    svc.close(uri)
    assert svc.completion()==[]
    with pytest.raises(ValueError): svc.open((tmp_path.parent/"outside.py").as_uri(),"")
