from pyweb.database import Database
from pyweb.feature_rollout import FeatureRollout,FeatureAssignment

def test_rollout_planning():
    db=Database("sqlite://")
    FeatureAssignment.__table__.create(db.engine)
    try:
        r=FeatureRollout(db)
        subjects=["one","two"]
        eligible={"one":True,"two":False}
        assert r.decisions_for("beta",eligible,basis_points=10000)["two"]["reason"]=="ineligible"
        assert r.enabled_subjects("beta",eligible,basis_points=10000)==("one",)
        assert r.disabled_subjects("beta",eligible,basis_points=10000)==("two",)
        assert r.decision_summary("beta",eligible,basis_points=10000)=={"total":2,"enabled":1,"ineligible":1,"overrides":0}
        assert r.bucket_range("beta",subjects,lower=0,upper=10000)==tuple(subjects)
        assert len(r.ordered_cohort("beta",subjects))==2
        assert r.minimum_rate_for("beta",subjects)==max(r.rate_for_subject("beta",s) for s in subjects)
        assert r.cohort_at_rates("beta",subjects,[0,10000])=={0:(),10000:tuple(subjects)}
        assert all(a==b for a,b in r.compare_namespaces("beta",subjects,"default").values())
    finally:
        db.dispose()
