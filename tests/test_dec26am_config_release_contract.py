import pytest
from pyweb.config_release_contract import ConfigRelease

def ref(k):return "$"+"{"+k+"}"
def release(value="private"):
    return ConfigRelease([("defaults",{"APP_NAME":"MSS","SECRET":value,"URL":"prefix"+ref("SECRET"),"NAME":ref("APP_NAME")})],secret_keys=["SECRET"],public_keys=["NAME"])

def test_export_explicit():
    r=release()
    assert r.public_values()=={"NAME":"MSS"}
    assert r.catalog()["URL"]["secret"]
    assert "private" not in repr(r.catalog()) and "private" not in repr(r)

def test_public_secret_rejected():
    with pytest.raises(ValueError):ConfigRelease([("env",{"SECRET":"x","URL":ref("SECRET")})],secret_keys=["SECRET"],public_keys=["URL"])

def test_dependency_graph():
    r=release()
    assert r.dependencies("URL")==("SECRET",)
    assert r.closure(["URL"])==("SECRET","URL")
    assert r.affected_by(["SECRET"])==("SECRET","URL")

def test_escape_not_reference():
    r=ConfigRelease([("env",{"A":"$"+ref("SECRET"),"SECRET":"x"})],secret_keys=["SECRET"],public_keys=["A"])
    assert r.dependencies("A")==() and r.public_values()=={"A":ref("SECRET")}

def test_source_contract_transitive():
    rows=[("default",{"APP_NAME":ref("NAME"),"NAME":"MSS"}),("override",{"NAME":"MSS"})]
    r=ConfigRelease(rows)
    with pytest.raises(PermissionError):r.require_sources({"APP_NAME":["default"]})
    assert r.require_sources({"APP_NAME":["default","override"]}) is r

def test_source_only_drift():
    rows=[("default",{"A":ref("B"),"B":"same"})]
    a=ConfigRelease(rows);b=ConfigRelease(rows+[("override",{"B":"same"})])
    report=a.diff(b,critical=["A"])
    assert report["changed"]==() and report["metadata_changed"]==("B",) and report["critical"]==("A",)
    with pytest.raises(RuntimeError):a.require_compatible(b,critical=["A"])

def test_secret_drift_metadata_only():
    a,b=release(),release("replacement")
    row=a.diff(b,critical=["URL"])
    assert row["changed"]==("SECRET","URL") and not row["ready"]
    assert "private" not in str(row) and "replacement" not in str(row)

def test_fingerprint():
    a,b=release(),release("other")
    key=b"k"*32
    assert a.fingerprint(key)==release().fingerprint(key)
    assert a.fingerprint(key)!=b.fingerprint(key)
    assert a.fingerprint(key)!=a.fingerprint(b"x"*32)
    assert a.require_fingerprint(key,a.fingerprint(key)) is a
    with pytest.raises(ValueError):b.require_fingerprint(key,a.fingerprint(key))

def test_immutable_input():
    values={"APP_NAME":"MSS"}
    r=ConfigRelease([("env",values)],public_keys=["APP_NAME"])
    values["APP_NAME"]="other"
    r.catalog()["APP_NAME"]["source"]="fake"
    assert r.public_values()=={"APP_NAME":"MSS"}
    assert r.settings().name=="MSS" and r.catalog()["APP_NAME"]["source"]=="env"

def test_removed_critical():
    a=ConfigRelease([("env",{"A":"x","B":"y"})])
    b=ConfigRelease([("env",{"B":"y"})])
    assert a.diff(b,critical=["A"])["critical"]==("A",)
    with pytest.raises(ValueError):a.fingerprint(b"short")
