import pytest
from contextlib import nullcontext
from types import SimpleNamespace as N
import pyweb.auth_password_rehash_workflow as m
H=N(verify=lambda *_:True,check_needs_rehash=lambda _:False,hash=lambda _:"new")
class S:
    def in_transaction(self):return True
    def get(self,*a):return N(password_hash="old")
D=N(transaction=lambda:nullcontext(S()))
def test_outcome():assert m.rehash_outcome("upgraded",changed=True)["verified"]
def test_upgrade():assert m.rehash_upgrade_outcome(S(),1,"a",H)["state"]=="current"
def test_tx():assert m.rehash_transaction_outcome(D,1,"a",H)["verified"]
def test_require():
    with pytest.raises(PermissionError):m.rehash_require_verified(m.rehash_outcome("conflict"))
def test_gate():assert m.rehash_login_gate(D,1,"a",H)["verified"]
def test_counts():assert m.rehash_outcome_counts([m.rehash_outcome("current")])=={"current":1}
def test_observe():
    rows=[];m.rehash_observed_login(D,1,"a",H,rows.append);assert rows[0]["state"]=="current"
def test_service():assert m.rehash_login_service(D,H)(1,"a")["verified"]
def test_retry():assert m.rehash_conflict_retry(D,1,"a",H)["state"]=="current"
def test_public():assert m.rehash_public_login_result(m.rehash_outcome("current"))=={"authenticated":True}
