from fastapi import FastAPI
from pyweb.route_inventory import filter_routes

def test_segment_filter():
    app = FastAPI()
    app.get("/api/items")(lambda: [])
    app.post("/api/items")(lambda: {})
    app.get("/apix")(lambda: [])
    result = filter_routes(app, method="GET", prefix="/api")
    assert len(result) == 1
    assert result[0][1] == "/api/items"
