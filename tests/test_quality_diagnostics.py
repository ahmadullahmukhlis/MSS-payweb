import json
from types import SimpleNamespace
import pytest
from pyweb.quality_diagnostics import parse_diagnostics,quality_report,report_json


def finding(path,code="F401",row=1):
    return {"filename":str(path),"code":code,"message":"Unused import",
            "location":{"row":row,"column":1},"end_location":{"row":row,"column":2},"fix":{}}


def project(tmp_path):
    (tmp_path/"pyproject.toml").write_text("[project]\nname='example'\nversion='0.1'\n")
    (tmp_path/"ruff").touch()
    (tmp_path/"main.py").touch()
    return tmp_path/"ruff"


def test_report_and_command(tmp_path):
    exe=project(tmp_path)
    calls=[]
    def capture(argv,**kw):
        calls.append((argv,kw))
        return SimpleNamespace(returncode=1,stdout=json.dumps([
            finding(tmp_path/"main.py",row=2),finding(tmp_path/"main.py",row=1)]).encode())
    report=quality_report(tmp_path,executable=exe,paths=["main.py"],capture=capture)
    assert report["total"]==report["fixable"]==2
    assert report["by_code"]=={"F401":2}
    assert [r["row"] for r in report["diagnostics"]]==[1,2]
    assert report["diagnostics"][0]["path"]=="main.py"
    assert json.loads(report_json(report))==report
    assert "--no-fix" in calls[0][0] and "--force-exclude" in calls[0][0]


def test_clean_and_tool_failure(tmp_path):
    exe=project(tmp_path)
    assert quality_report(tmp_path,executable=exe,capture=lambda *a,**k:
        SimpleNamespace(returncode=0,stdout=b"[]"))["success"]
    with pytest.raises(RuntimeError):
        quality_report(tmp_path,executable=exe,capture=lambda *a,**k:
            SimpleNamespace(returncode=2,stdout=b"[]"))
    with pytest.raises(ValueError):
        quality_report(tmp_path,executable=exe,capture=lambda *a,**k:
            SimpleNamespace(returncode=1,stdout=b"[]"))


def test_invalid_diagnostics(tmp_path):
    for raw in (b'[{"code":"A","code":"B"}]',json.dumps([finding(tmp_path.parent/"other.py")]).encode()):
        with pytest.raises(ValueError):
            parse_diagnostics(raw,tmp_path)
    with pytest.raises(ValueError):
        parse_diagnostics(json.dumps([finding("a.py"),finding("b.py")]).encode(),tmp_path,maximum=1)


def test_outside_project_and_config(tmp_path):
    exe=project(tmp_path)
    with pytest.raises(ValueError):
        quality_report(tmp_path,executable=exe,paths=[".."])
    with pytest.raises(ValueError):
        quality_report(tmp_path,executable=exe,config="main.py")
