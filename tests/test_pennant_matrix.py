import pytest
from pyweb import Database
from pyweb.pennant import Features,Feature
from pyweb.persistent_feature_assignments import FeatureAssignment,Assignments
from pyweb.pennant_matrix import feature_matrix
def test_matrix_preserves_eligibility_and_authorization():
    db=Database("sqlite://");FeatureAssignment.__table__.create(db.engine)
    flags=Features(db,{"reports":Feature(10000,lambda p:p is True),"export":Feature(0)})
    try:
        Assignments(db).set("export","alice",True)
        Assignments(db).set("reports","bob",True)
        calls=[]
        def resolver(actor,subject):calls.append(subject);return subject=="alice"
        with pytest.raises(PermissionError):
            feature_matrix(flags,1,["alice","bob"],["reports"],resolve_subject=resolver,authorize=lambda a,n,s:s!="bob")
        assert calls==[]
        matrix=feature_matrix(flags,1,["alice","bob"],["reports","export"],resolve_subject=resolver,authorize=lambda *a:True)
        assert matrix=={"alice":{"reports":True,"export":True},"bob":{"reports":False,"export":False}}
    finally:db.engine.dispose()
