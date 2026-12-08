from pyweb.core import Application
from pyweb.core_route_registration_audit import route_conflicts
def test_conflicts():
    app=Application()
    def handler():return {}
    app.add_api_route("/sample",handler,methods=["GET"],name="first")
    app.add_api_route("/sample",handler,methods=["GET"],name="second")
    assert route_conflicts(app)["paths"][0]["routes"]==["first","second"]
