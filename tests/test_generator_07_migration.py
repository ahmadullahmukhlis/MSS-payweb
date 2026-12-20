from pathlib import Path
import ast
import pytest
from pyweb.cli import main

def test_model_migration(tmp_path,monkeypatch):
    monkeypatch.chdir(tmp_path);Path("main.py").touch()
    assert main(["make:model","Product","-m"])==0
    from pyweb.database import Database
    from pyweb.migrations import Migrator
    from sqlalchemy import inspect
    db=Database("sqlite://")
    m=Migrator(db)
    assert len(m.upgrade())==1
    assert {c["name"] for c in inspect(db.engine).get_columns("products")}=={"id","name"}
    assert m.rollback()
    assert not inspect(db.engine).has_table("products")
    db.engine.dispose()
