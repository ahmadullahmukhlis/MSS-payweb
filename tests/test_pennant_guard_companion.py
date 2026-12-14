import importlib.util
import tomllib
from pathlib import Path

import pytest
from fastapi import Depends, FastAPI, HTTPException
from fastapi.testclient import TestClient

from pyweb import Database
from pyweb.pennant import Feature, Features
from pyweb.pennant_guard import FeatureContext, require_feature
from pyweb.persistent_feature_assignments import Assignments, FeatureAssignment


def test_guard_enforces_rollout_assignment_and_eligibility(tmp_path):
    db = Database("sqlite:///" + str(tmp_path / "flags.sqlite"))
    FeatureAssignment.__table__.create(db.engine)
    try:
        flags = Features(db, {"reports": Feature(0, lambda p: p["paid"])})
        app = FastAPI()
        state = {"context": FeatureContext("alice", {"paid": True})}

        def authenticated_context():
            if state["context"] is None:
                raise HTTPException(status_code=401)
            return state["context"]

        @app.get("/reports")
        def reports(context=Depends(require_feature(flags, "reports", authenticated_context))):
            return {"subject": context.subject}

        with TestClient(app) as client:
            assert client.get("/reports").status_code == 404
            Assignments(db).set("reports", "alice", True)
            assert client.get("/reports").json() == {"subject": "alice"}
            state["context"] = FeatureContext("alice", {"paid": False})
            assert client.get("/reports").status_code == 404
            state["context"] = FeatureContext("bob", {"paid": True})
            assert client.get("/reports").status_code == 404
            state["context"] = FeatureContext("", {"paid": True})
            assert client.get("/reports").status_code == 404
            state["context"] = FeatureContext("alice", None)
            assert client.get("/reports").status_code == 404
            state["context"] = None
            assert client.get("/reports").status_code == 401
        with pytest.raises(ValueError):
            require_feature(flags, "unknown", authenticated_context)
    finally:
        db.engine.dispose()


def test_companion_exports_and_dependency_pin():
    root = Path(__file__).resolve().parents[1]
    package = root / "packages/pennant"
    core = tomllib.loads((root / "pyproject.toml").read_text())["project"]
    meta = tomllib.loads((package / "pyproject.toml").read_text())["project"]
    assert meta["version"] == core["version"]
    assert meta["dependencies"] == ["mss-pyweb==" + core["version"]]
    spec = importlib.util.spec_from_file_location(
        "companion_pennant", package / "src/mss_pyweb_pennant/__init__.py"
    )
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    assert all(hasattr(module, name) for name in module.__all__)
    assert module.require_feature is require_feature


def test_integrated_exports_resolve_to_core():
    import importlib
    path=Path(__file__).resolve().parents[1]/"packages/pennant/src/mss_pyweb_pennant/__init__.py"
    spec=importlib.util.spec_from_file_location("mss_pyweb_pennant",path)
    companion=importlib.util.module_from_spec(spec)
    spec.loader.exec_module(companion)
    for module,name in [["pennant_snapshot","snapshot_router"],["pennant_bulk","change_assignments"],["pennant_multi_guard","require_features"],["pennant_assignment_inventory","assignment_page"]]:
        assert name in companion.__all__
        assert getattr(companion,name) is getattr(importlib.import_module('pyweb.'+module),name)
    assert len(companion.__all__)==len(set(companion.__all__))


def test_management_public_api():
    import importlib
    spec=importlib.util.spec_from_file_location("companion_management",Path(__file__).resolve().parents[1]/"packages/pennant/src/mss_pyweb_pennant/__init__.py")
    companion=importlib.util.module_from_spec(spec)
    spec.loader.exec_module(companion)
    for module,source,public in [["pennant_admin_api","admin_router","admin_router"],["pennant_explain_api","explanation_router","explanation_router"],["pennant_explain","explain_feature","explain_feature"]]:
        assert public in companion.__all__
        assert getattr(companion,public) is getattr(importlib.import_module("pyweb."+module),source)
    assert len(companion.__all__)==len(set(companion.__all__))
