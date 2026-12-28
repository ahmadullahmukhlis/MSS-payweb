from itertools import repeat
from types import SimpleNamespace as N
import pytest
from fastapi import HTTPException
from pyweb.core_provider_startup_contract import ServiceContract

def test_contract_snapshot_and_duplicates():
    source={"a":int}
    contract=ServiceContract(source)
    source["a"]=str
    assert contract.contract_types()=={"a":int}
    with pytest.raises(TypeError):contract.requirements["a"]=str
    with pytest.raises(ValueError):ServiceContract([("a",int),("a",str)])

def test_bounded_contract_and_invalid_keys():
    with pytest.raises(ValueError):ServiceContract(repeat(("a",int)))
    for key in ("",None,[]):
        with pytest.raises(ValueError):ServiceContract([(key,int)])

def test_selection_and_exclusion_validation():
    c=ServiceContract({"a":int,"b":str})
    for keys in ("a",["missing"],["a","a"],[[]]):
        with pytest.raises(ValueError):c.select(keys)
        with pytest.raises(ValueError):c.without(keys)
    assert c.without(["a"]).keys()==("b",)

def test_boot_checks_all_bindings_before_resolution():
    calls=[]
    app=N(container=N(bound=lambda k:k=="a",resolve=lambda k:calls.append(k) or 1))
    with pytest.raises(RuntimeError):ServiceContract({"a":int,"b":int}).boot(app)
    assert calls==[]

def test_type_mismatch_stops_subsequent_resolution():
    calls=[]
    app=N(container=N(bound=lambda k:True,resolve=lambda k:calls.append(k) or "wrong"))
    with pytest.raises(TypeError):ServiceContract({"a":int,"b":int}).boot(app)
    assert calls==["a"]

def test_dependency_failure_is_private():
    c=ServiceContract({"a":int})
    def resolve(k):pytest.fail("missing binding must not resolve")
    dep=c.contract_dependency("a",lambda:None)
    with pytest.raises(HTTPException) as exc:dep(N(container=N(bound=lambda k:False,resolve=resolve)))
    assert exc.value.status_code==503 and exc.value.headers["Cache-Control"]=="no-store"
