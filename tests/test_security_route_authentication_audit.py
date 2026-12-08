from fastapi import FastAPI,Depends
from pyweb.security_route_authentication_audit import unprotected_routes
def test_audit():
    app=FastAPI()
    def auth():return 1
    @app.get("/private",dependencies=[Depends(auth)])
    def private():return {}
    @app.get("/public")
    def public():return {}
    @app.post("/missing")
    def missing():return {}
    assert unprotected_routes(app,authentication=[auth],public=[("GET","/public")])==[("POST","/missing")]
