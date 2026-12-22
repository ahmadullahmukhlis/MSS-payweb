import pytest
from pyweb.oauth_scope_delegation_contract import *
# Use a real ScopePolicy; construct through its documented scope inventory.
from pyweb.oauth_scope_policy import ScopePolicy
def setup():
    p=ScopePolicy(allowed={"read","write"})
    return p,delegation_grant(p,"u","api",["read","write"],100)
def test_chain():
    p,g=setup();assert delegation_chain(p,[g],now=1)==(g,)
def test_terminal():
    p,g=setup();assert delegation_chain_terminal(p,[g],now=1)==g
def test_report():
    p,g=setup();assert delegation_chain_report(p,[g],now=1)["depth"]==1
def test_require():
    p,g=setup();assert delegation_chain_require(p,[g],now=1,subject="u",audience="api",required=["read"])==g
def test_documents():
    p,g=setup();assert delegation_chain_documents(p,[g],now=1)==(delegation_document(g),)
def test_load():
    p,g=setup();assert delegation_chain_load(p,[delegation_document(g)],now=1)==(g,)
def test_digest():
    p,g=setup();assert len(delegation_chain_digest(p,[g],now=1))==64
def test_confirm():
    p,g=setup()
    with pytest.raises(ValueError):delegation_chain_confirm(p,[g],"0"*64,now=1)
def test_append():
    p,g=setup();assert delegation_chain_append(p,[g],["read"],now=1,ceiling=["read"],expires_at=50)[-1].scopes=="read"
def test_auth():
    p,g=setup()
    with pytest.raises(PermissionError):delegation_chain_authorized(p,[g],now=1,actor=None,authorize=lambda *_:True)
