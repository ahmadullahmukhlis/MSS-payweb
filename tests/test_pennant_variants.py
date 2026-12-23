import pytest
from sqlalchemy import create_engine
from sqlalchemy.orm import Session
from sqlalchemy.pool import StaticPool
from contextlib import contextmanager
from fastapi import FastAPI, Depends
from fastapi.testclient import TestClient
from pyweb.pennant import Features, Feature
from pyweb.persistent_feature_assignments import FeatureAssignment, Assignments
from pyweb.pennant_guard import FeatureContext
from pyweb.pennant_variants import Experiment, variant_dependency


class DB:
    def __init__(self):
        self.engine = create_engine("sqlite://",poolclass=StaticPool,
                                    connect_args={"check_same_thread":False})
        FeatureAssignment.__table__.create(self.engine)
    @contextmanager
    def transaction(self):
        with Session(self.engine) as s, s.begin():
            yield s


def test_stable_allocation_and_batch():
    db = DB()
    flags = Features(db,{"checkout":Feature(10000)})
    weights = {"control":5000,"new":5000}
    a = Experiment(flags,"checkout",weights,control="control")
    b = Experiment(flags,"checkout",weights,control="control")
    subjects = [(str(i),object()) for i in range(100)]
    assert a.decisions(subjects) == b.decisions(subjects)
    assert {d.variant for d in a.decisions(subjects)} == {"control","new"}
    weights["new"] = 0
    assert a.allocation()["new"] == 5000


def test_zero_weight_and_override():
    db = DB()
    flags = Features(db,{"checkout":Feature(10000)})
    experiment = Experiment(flags,"checkout",{"control":10000,"new":0},control="control")
    assert experiment.decide("u",object()).variant == "control"
    with pytest.raises(PermissionError):
        experiment.decide("u",object(),override="new")
    assert experiment.decide("u",object(),override="new",authorize_override=lambda *a: True).variant == "new"
    Assignments(db).set("checkout","u",False)
    assert experiment.decide("u",object(),override="new",authorize_override=lambda *a: True).reason == "disabled"


@pytest.mark.parametrize("weights",[{"control":1,"new":1},{"control":True,"new":9999},{"control":10000}])
def test_bad_weights(weights):
    flags = Features(DB(),{"checkout":Feature(10000)})
    with pytest.raises(ValueError):
        Experiment(flags,"checkout",weights,control="control")


def test_eligibility_and_fastapi_dependency():
    flags = Features(DB(),{"checkout":Feature(10000)})
    experiment = Experiment(flags,"checkout",{"control":0,"new":10000},
                            control="control",eligible=lambda p:p=="staff")
    assert experiment.decide("u","visitor").variant == "control"
    app = FastAPI()
    def context():
        return FeatureContext("u","staff")
    @app.get("/")
    def endpoint(variant=Depends(variant_dependency(experiment,context))):
        return {"variant":variant}
    assert TestClient(app).get("/").json() == {"variant":"new"}


def test_batch_duplicate_rejected():
    flags = Features(DB(),{"checkout":Feature(10000)})
    experiment = Experiment(flags,"checkout",{"control":0,"new":10000},control="control")
    with pytest.raises(ValueError):
        experiment.decisions([("u",1),("u",2)])
