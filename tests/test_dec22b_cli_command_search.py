import pytest
from pyweb.cli_command_search import *
R=[{"name":"make:model","description":"Create model"},{"name":"migrate","description":"Apply database"}]
def test_score():assert command_search_score(R[0],"make:model")==1000
def test_rank():assert ranked_command_search(R,"model")== (R[0],)
def test_counts():assert command_namespace_counts(R)=={"make":1,"general":1}
def test_digest():assert command_catalog_digest(R)==command_catalog_digest(R[::-1])
def test_snapshot():assert command_catalog_snapshot(R)["commands"]==tuple(R)
def test_verify():
    with pytest.raises(ValueError):verify_command_catalog_snapshot({"commands":R,"digest":"x"})
def test_required():
    with pytest.raises(LookupError):require_commands(R,["missing"])
def test_select():assert command_namespace_select(R,["make"])==(R[0],)
def test_compat():assert not command_release_compatibility(command_catalog_snapshot(R),command_catalog_snapshot(R[:1]))["compatible"]
def test_release():assert require_command_release(command_catalog_snapshot(R),command_catalog_snapshot(R))["compatible"]
