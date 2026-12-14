from fastapi import FastAPI
from pyweb.ecosystem_cli import export_routes
import pytest
def test_cli_exports_query_and_form_helpers(tmp_path):
    app=FastAPI()
    @app.get("/orders/{identity}",name="orders.show")
    def show(identity:int):return {}
    target=tmp_path/"routes.ts"
    export_routes(app,target,["orders.show"])
    source=target.read_text()
    assert "orders.show" in source and "export function withQuery" in source and "export function form" in source
    assert "\x00" not in source
    with pytest.raises(FileExistsError):export_routes(app,target,["orders.show"])
