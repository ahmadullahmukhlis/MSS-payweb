from fastapi import FastAPI
import pytest
from pyweb import Database
from pyweb.ecosystem_cli import install_schema,export_routes,main
from sqlalchemy import inspect

def test_schema_and_route_export(tmp_path):
    db=Database("sqlite://")
    try:
        assert install_schema(db,"passport")==["pyweb_machine_grants"]
        assert "pyweb_machine_grants" in inspect(db.engine).get_table_names()
        assert install_schema(db,"passport")==["pyweb_machine_grants"]
        with pytest.raises(ValueError):install_schema(db,"unknown")
        app=FastAPI()
        @app.get("/orders",name="orders")
        def orders():return {}
        path=export_routes(app,tmp_path/"routes.ts",["orders"])
        assert '["orders"]' in path.read_text()
        with pytest.raises(FileExistsError):export_routes(app,path,["orders"])
        assert main(["echo:install",str(tmp_path)])==0
        assert (tmp_path/"echo.mjs").is_file()
    finally:db.engine.dispose()
