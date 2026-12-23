import pytest
from fastapi import FastAPI, Depends
from fastapi.testclient import TestClient
from pyweb.form_typed_fields import Field
from pyweb.form_urlencoded import FormData
from pyweb.form_nested_fields import NestedForm


def schema():
    return NestedForm({"customer.name": Field(), "customer.age":Field(int),
                       "tags":Field(multiple=True, maximum=2),
                       "customer.city":Field(required=False, default="Kabul")})


def test_nested_values_and_default():
    result = schema().decode(FormData("customer%5Bname%5D=Ali&customer%5Bage%5D=25&tags%5B%5D=a&tags%5B%5D=b"))
    assert result == {"customer":{"name":"Ali","age":25,"city":"Kabul"},"tags":["a","b"]}


@pytest.mark.parametrize("fields",[{"a":Field(),"a.b":Field()},{"a.__proto__":Field()},
                                  {"a..b":Field()},{"a.constructor":Field()}])
def test_invalid_schema(fields):
    with pytest.raises(ValueError):
        NestedForm(fields)


@pytest.mark.parametrize("raw", ["customer.name=Ali", "tags=a", "tags[0]=a",
                                 "customer[name]=a&customer[name]=b",
                                 "customer[name]=a&customer[age]=2&tags[]=a&tags[]=b&tags[]=c"])
def test_invalid_forms(raw):
    with pytest.raises(ValueError):
        schema().decode(FormData(raw))


def test_dependency():
    app=FastAPI()
    contract=schema()
    def user():
        return "operator"
    def allow(actor,request):
        return request.headers.get("x-allow")=="yes"
    @app.post("/")
    def endpoint(data=Depends(contract.dependency(user,allow,max_bytes=200))):
        return data
    client=TestClient(app)
    headers={"content-type":"application/x-www-form-urlencoded","x-allow":"yes"}
    raw="customer[name]=Ali&customer[age]=25&tags[]=a"
    assert client.post("/",content=raw,headers=headers).json()["customer"]["age"]==25
    assert client.post("/",content="x"*201,headers=headers).status_code==413
    denied=client.post("/",content="bad",headers={"content-type":"text/plain"})
    assert denied.status_code==403 and denied.headers["cache-control"]=="private, no-store"
    assert client.post("/",content=raw,headers={**headers,"content-type":"application/x-www-form-urlencoded; charset=latin1"}).status_code==415
    assert client.post("/",content="tags[]=a",headers=headers).status_code==422
