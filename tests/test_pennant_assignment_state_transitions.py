import pytest
from pyweb import Database
from pyweb.pennant import Feature,Features
from pyweb.persistent_feature_assignments import Assignments,FeatureAssignment
from pyweb.pennant_conditional import (
    assignment_state_plan,assignment_state_digest,preview_assignment_states,compare_assignment_states,
)


@pytest.fixture
def setup():
    db=Database("sqlite://")
    FeatureAssignment.__table__.create(db.engine)
    yield Features(db,{"reports":Feature(),"billing":Feature()}),Assignments(db)
    db.engine.dispose()


def apply(features,changes,**options):
    return compare_assignment_states(features,1,changes,**{"authorize":lambda *a:True,"confirmed":True,**options})


def test_create_absent(setup):
    f,a=setup
    assert apply(f,[("reports","alice",None,False)])
    assert a.get_many("alice",["reports"])=={"reports":False}


def test_existing_disabled_not_absent(setup):
    f,a=setup;a.set("reports","alice",False)
    assert not apply(f,[("reports","alice",None,True)])
    assert a.get_many("alice",["reports"])=={"reports":False}


def test_mixed_transitions(setup):
    f,a=setup;a.set("reports","alice",False);a.set("billing","bob",True)
    assert apply(f,[("reports","alice",False,True),("billing","bob",True,None),("reports","bob",None,False)])
    assert a.get_many("alice",["reports"])=={"reports":True}
    assert a.get_many("bob",["billing","reports"])=={"reports":False}


def test_conflict_rolls_back_insert(setup):
    f,a=setup
    assert not apply(f,[("billing","alice",None,True),("reports","alice",True,False)])
    assert a.get_many("alice",["billing","reports"])=={}


def test_denial_preflight(setup):
    f,a=setup
    changes=[("billing","alice",None,True),("reports","bob",None,True)]
    with pytest.raises(PermissionError):apply(f,changes,authorize=lambda actor,name,subject,value:subject=="alice")
    assert a.get_many("alice",["billing"])=={}


def test_confirmation_required(setup):
    f,a=setup
    with pytest.raises(PermissionError):apply(f,[("reports","alice",None,True)],confirmed=1)


def test_nonmutating_preview(setup):
    f,a=setup
    changes=[("reports","alice",None,True)]
    report=preview_assignment_states(f,1,changes,lambda *a:True)
    assert report["ready"] and report["changes"][0]["current"] is None
    assert not a.get_many("alice",["reports"])
    assert apply(f,changes,expected_digest=report["digest"])
    assert not preview_assignment_states(f,1,changes,lambda *a:True)["ready"]


def test_digest_order_and_mismatch(setup):
    f,a=setup
    rows=[("reports","alice",None,True),("billing","bob",None,False)]
    assert assignment_state_digest(f,rows)==assignment_state_digest(f,list(reversed(rows)))
    with pytest.raises(ValueError):apply(f,rows,expected_digest="0"*64)
    assert not a.get_many("alice",["reports"])


def test_invalid_transitions(setup):
    f,a=setup
    for row in (("reports","alice",None,None),("reports","alice",0,True),("unknown","alice",None,True)):
        with pytest.raises(ValueError):assignment_state_plan(f,[row])


def test_duplicate_keys(setup):
    f,a=setup
    with pytest.raises(ValueError):apply(f,[("reports","alice",None,True),("reports","alice",None,False)])
    assert not a.get_many("alice",["reports"])
