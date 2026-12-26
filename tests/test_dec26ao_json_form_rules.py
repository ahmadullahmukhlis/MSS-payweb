import pytest
from fastapi import Depends,FastAPI
from fastapi.testclient import TestClient
from pyweb.form_json_rules import RuleJsonForm,FieldConstraint as C
from pyweb.form_composite import CompositeForm
from pyweb.form_typed_fields import Field
from pyweb.form_indexed_repeater import IndexedFormRepeater
from pyweb.validation import ValidationError

def build(rules,**options):
    return RuleJsonForm(CompositeForm({"limit":Field(int),"note":Field(required=False)},
        repeaters=[IndexedFormRepeater("items",{"qty":Field(int),"sku":Field()})]),rules,**options)

def data(qty=2):return {"limit":3,"items":[{"qty":qty,"sku":"A"}]}

def test_typed_cross_field():
    f=build([C("items.*.qty",lambda v,row,root:v<=root["limit"],"Too large.")])
    assert f.result(data())["valid"]
    assert f.result(data(4))["errors"]=={"items.0.qty":["Too large."]}

def test_multiple_rows():
    f=build([C("items.*.qty",lambda v,*a:v>0,"Positive quantity required.")])
    row=data(-1);row["items"].append({"qty":0,"sku":"B"})
    assert set(f.result(row)["errors"])=={"items.0.qty","items.1.qty"}

def test_missing_policy():
    f=build([C("note",lambda *a:False,"Missing.")])
    assert f.result(data())["valid"]
    f=build([C("note",lambda v,*a:v is not None,"Missing.",True)])
    assert f.result(data())["errors"]=={"note":["Missing."]}

def test_messages():
    f=build([C("limit",lambda *a:False,"First."),C("limit",lambda *a:False,"Second.")])
    assert f.result(data())["errors"]=={"limit":["First.","Second."]}

def test_unknown_constraint():
    with pytest.raises(ValueError):build([C("items.*.secret",lambda *a:True,"Invalid.")])

def test_check_budget():
    f=build([C("limit",lambda *a:pytest.fail("budget"),"Invalid."),C("items.*.qty",lambda *a:True,"Invalid.")],max_checks=1)
    assert f.result(data())["errors"]=={"_payload":["Form rule budget exceeded."]}

def test_mutation_isolation():
    def check(v,row,root):row["qty"]=99;root["limit"]=100;return True
    f=build([C("items.*.qty",check,"Invalid.")])
    assert f.decode(data())==data()

def test_batch_preflight():
    f=build([C("limit",lambda *a:pytest.fail("unauthorized"),"Invalid.")])
    with pytest.raises(PermissionError):f.batch_result([data(),data()],actor="u",authorize=lambda a,i,v:i==0)

def test_batch_errors():
    f=build([C("items.*.qty",lambda v,*a:v>0,"Invalid.")])
    opts={"actor":"u","authorize":lambda *a:True}
    row=f.batch_result([data(),data(-1)],**opts)
    assert row["accepted"]==1 and row["rejected"]==1
    with pytest.raises(ValidationError) as exc:f.require_batch([data(),data(-1)],**opts)
    assert exc.value.errors=={"1.items.0.qty":["Invalid."]}

def test_http():
    f=build([C("items.*.qty",lambda v,*a:v>0,"Invalid.")])
    app=FastAPI()
    @app.post("/")
    def submit(value=Depends(f.dependency(lambda:"u",lambda *a:True))):return value
    with TestClient(app) as c:
        assert c.post("/",json=data()).status_code==200
        r=c.post("/",json=data(-1))
        assert r.status_code==422 and r.json()["detail"]["errors"]=={"items.0.qty":["Invalid."]}
