import json
from io import StringIO
from pyweb.cli_release_dashboard import show_release_report, release_summary

WARNING={"level":"warning","code":"environment","message":"Set APP_ENV=production"}
ERROR={"level":"error","code":"debug","message":"Disable APP_DEBUG"}

def test_warning_modes():
    assert release_summary([WARNING])["status"]=="warnings"
    assert release_summary([WARNING],strict=True)["status"]=="blocked"

def test_errors():
    out=StringIO()
    assert show_release_report([WARNING,ERROR],stream=out,color_mode=False)==1
    assert "Errors: 1" in out.getvalue()
    assert "Warnings: 1" in out.getvalue()
    assert "Disable APP_DEBUG" in out.getvalue()

def test_empty_report():
    out=StringIO()
    assert show_release_report([],stream=out,color_mode=False)==0
    assert "Independent production security review" in out.getvalue()
    assert "\x1b[" not in out.getvalue()

def test_json_strict():
    out=StringIO()
    assert show_release_report([WARNING],strict=True,as_json=True,stream=out)==1
    data=json.loads(out.getvalue())
    assert data["status"]=="blocked"
    assert data["independent_review_required"] is True

def test_cli(tmp_path,monkeypatch,capsys):
    from pyweb.cli import main
    import pyweb.release as release
    monkeypatch.chdir(tmp_path)
    monkeypatch.setattr(release,"checks",lambda:[WARNING])
    assert main(["release:check","--json","--strict"])==1
    assert json.loads(capsys.readouterr().out)["warnings"]==1
    assert main(["release:check"])==0
    assert "WARNING" in capsys.readouterr().out
