import pytest
from pyweb import database_migration_revision_contract as m
@pytest.fixture
def policy(): return m.revision_fleet_policy({"primary":["r2"],"replica":["r1"]})

def test_revision_digest(policy):
    assert m.revision_digest(["a","b"])==m.revision_digest(["b","a"])

def test_revision_policy_digest(policy):
    assert len(m.revision_policy_digest(policy))==64

def test_revision_policy_require_digest(policy):
    assert m.revision_policy_require_digest(policy,m.revision_policy_digest(policy))==policy

def test_revision_policy_checkpoint(policy):
    assert m.revision_policy_checkpoint(policy)["policy"]==policy

def test_revision_checkpoint_restore(policy):
    assert m.revision_checkpoint_restore(m.revision_policy_checkpoint(policy))==policy

def test_revision_rollout_select(policy):
    assert m.revision_rollout_select(policy,["primary"])["expected"]=={"primary":("r2",)}

def test_revision_rollout_batches(policy):
    assert len(m.revision_rollout_batches(policy,size=1))==2

def test_revision_report_validate(policy):
    assert m.revision_report_validate(["r2"],m.revision_summary(["r2"],["r2"]))["matches"]

def test_revision_verified_fleet(policy):
    assert m.revision_verified_fleet(policy,{"primary":m.revision_summary(["r2"],["r2"]),"replica":m.revision_summary(["r1"],["r1"])})["ready"]

def test_revision_rollout_admit(policy):
    assert m.revision_rollout_admit(policy,{"primary":m.revision_summary(["r2"],["r2"]),"replica":m.revision_summary(["r1"],["r1"])},m.revision_policy_digest(policy))["ready"]

def test_invalid_checkpoint(policy):
    c=m.revision_policy_checkpoint(policy);c["digest"]="0"*64
    with pytest.raises(ValueError):m.revision_checkpoint_restore(c)
