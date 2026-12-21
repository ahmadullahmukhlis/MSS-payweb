import pytest
from pyweb.migration_generator import *
R={"operation":"AddColumnOp","table":"users","column":"name"}
def policy():return migration_review_policy(allowed_tables=["users"],allowed_operations=["AddColumnOp"])
class G:
    def changes(self):return [R]
    def schema_digest(self):return "a"*64
    def pending(self):return []
def test_inventory():
    with pytest.raises(ValueError):migration_change_inventory([{}])
def test_policy():
    with pytest.raises(ValueError):migration_review_policy(allowed_tables=[],allowed_operations=["a"])
def test_changes():assert migration_review_changes([R],policy())["allowed"]
def test_require():
    with pytest.raises(PermissionError):migration_require_review([{**R,"table":"other"}],policy())
def test_digest():assert len(migration_review_digest([R]))==64
def test_snapshot():assert migration_review_snapshot(G(),policy())["changes"]==(R,)
def test_unchanged():
    with pytest.raises(PermissionError):migration_review_unchanged(G(),policy(),"bad")
def test_table():assert migration_review_table_report([R])=={"users":1}
def test_schema():assert migration_review_schema_gate(G(),"a"*64)
def test_release():assert not migration_review_release(G(),policy(),"a"*64)["ready"]
