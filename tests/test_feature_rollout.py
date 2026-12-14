import pytest
from pyweb import Database
from pyweb.persistent_feature_assignments import FeatureAssignment, Assignments
from pyweb.feature_rollout import FeatureRollout

def test_rollout_and_overrides(tmp_path):
    db = Database('sqlite:///' + str(tmp_path / 'rollout.db'))
    FeatureAssignment.__table__.create(db.engine)
    try:
        rollout = FeatureRollout(db, namespace='release')
        subject = 'account-1'
        bucket = rollout.bucket('new-ui', subject)
        assert not rollout.enabled('new-ui', subject, basis_points=bucket)
        assert rollout.enabled('new-ui', subject, basis_points=bucket + 1)
        assert FeatureRollout(db, namespace='release').bucket('new-ui', subject) == bucket
        Assignments(db).set('new-ui', subject, False)
        assert not rollout.enabled('new-ui', subject, basis_points=10000)
        Assignments(db).set('new-ui', subject, True)
        assert rollout.enabled('new-ui', subject, basis_points=0)
        assert not rollout.enabled('new-ui', subject, basis_points=10000, eligible=False)
        with pytest.raises(ValueError):
            rollout.enabled('new-ui', subject, basis_points=True)
    finally:
        db.engine.dispose()
