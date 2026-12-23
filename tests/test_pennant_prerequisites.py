import pytest
from sqlalchemy import create_engine
from sqlalchemy.orm import Session
from contextlib import contextmanager
from fastapi import FastAPI, Depends
from fastapi.testclient import TestClient

from pyweb.pennant import Feature, Features
from pyweb.persistent_feature_assignments import FeatureAssignment, Assignments
from pyweb.pennant_guard import FeatureContext
from pyweb.pennant_prerequisites import DependentFeatures, require_dependent_feature


class DB:
    def __init__(self):
        from sqlalchemy.pool import StaticPool
        self.engine = create_engine("sqlite://", poolclass=StaticPool,
                                    connect_args={"check_same_thread": False})
        FeatureAssignment.__table__.create(self.engine)
    @contextmanager
    def transaction(self):
        with Session(self.engine) as s, s.begin():
            yield s


def setup():
    db = DB()
    features = Features(db, {"base":Feature(0), "middle":Feature(10000),
                             "child":Feature(10000), "other":Feature(10000)})
    return db, features


def test_transitive_and_override():
    db, features = setup()
    catalog = DependentFeatures(features, {"child":["middle"],"middle":["base"]})
    Assignments(db).set("child","u",True)
    assert catalog.decisions("u",object(),names=["child"])["child"]["blocked_by"] == ("middle",)
    assert not catalog.active("child","u",object())
    Assignments(db).set("base","u",True)
    assert catalog.snapshot("u",object()) == dict.fromkeys(["base","middle","child","other"],True)


@pytest.mark.parametrize("graph", [{"base":["missing"]},{"base":["base"]},
                                   {"base":["child"],"child":["base"]},
                                   {"base":["middle","middle"]}])
def test_invalid_graph(graph):
    _, features = setup()
    with pytest.raises(ValueError):
        DependentFeatures(features, graph)


def test_single_batched_evaluation():
    db = DB()
    calls = []
    def eligible(principal):
        calls.append(principal)
        return True
    features = Features(db,{n:Feature(10000,eligible) for n in ["a","b","c"]})
    catalog = DependentFeatures(features,{"b":["a"],"c":["a","b"]})
    assert catalog.snapshot("u",42,names=["c","b"]) == {"c":True,"b":True}
    assert calls == [42,42,42]


def test_route_guard():
    db, features = setup()
    catalog = DependentFeatures(features,{"child":["base"]})
    app = FastAPI()
    def identity():
        return FeatureContext("u",object())
    @app.get("/feature",dependencies=[Depends(require_dependent_feature(catalog,"child",identity))])
    def route():
        return {"ok":True}
    client = TestClient(app)
    assert client.get("/feature").status_code == 404
    Assignments(db).set("base","u",True)
    assert client.get("/feature").json() == {"ok":True}
