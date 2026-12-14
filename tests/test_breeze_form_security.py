from html.parser import HTMLParser
from fastapi import FastAPI
from fastapi.testclient import TestClient
from pyweb.breeze import breeze_router
from pyweb.breeze_recovery import recovery_router
class Forms(HTMLParser):
    def __init__(self):super().__init__();self.forms=[]
    def handle_starttag(self,tag,attrs):
        if tag=="form":self.forms.append(dict(attrs))
def test_native_forms_never_send_credentials_in_query():
    app=FastAPI();app.include_router(breeze_router());app.include_router(recovery_router())
    with TestClient(app) as client:
        for path,target in {"login":"/api/auth/session/login","register":"/api/auth/register","forgot":"/api/account/password/forgot","reset":"/api/account/password/reset","verify":"/api/account/email/verify"}.items():
            response=client.get("/breeze/"+path);parser=Forms();parser.feed(response.text)
            assert response.status_code==200
            assert len(parser.forms)==1
            assert parser.forms[0]["method"]=="post"
            assert parser.forms[0]["action"]==target
