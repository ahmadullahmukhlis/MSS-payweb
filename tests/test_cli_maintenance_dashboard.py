import json
from io import StringIO
from pyweb.cli_maintenance_dashboard import show_maintenance
from pyweb.maintenance import Maintenance

def test_active_display():
    out=StringIO()
    show_maintenance({"active":True,"retry_after":30},stream=out,color_mode=False)
    assert "MAINTENANCE" in out.getvalue()
    assert "30 seconds" in out.getvalue()
    assert "503" in out.getvalue()
    assert "\x1b[" not in out.getvalue()

def test_available_display():
    out=StringIO()
    show_maintenance({"active":False},stream=out,color_mode=False)
    assert "AVAILABLE" in out.getvalue()
    assert "Retry after" not in out.getvalue()

def test_cli_duration(tmp_path,monkeypatch,capsys):
    from pyweb.cli import main
    import pyweb.maintenance as module
    monkeypatch.chdir(tmp_path)
    (tmp_path/"main.py").write_text("")
    monkeypatch.setattr(module.time,"time",lambda:1000)
    assert main(["down","--retry","60","--duration","30"])==0
    assert json.loads(capsys.readouterr().out)=={"active":True,"retry_after":30}
    assert Maintenance(tmp_path).status(now=1030)=={"active":False}
    assert main(["maintenance:status","--table"])==0
    assert "MAINTENANCE" in capsys.readouterr().out
    assert main(["up","--table"])==0
    assert "AVAILABLE" in capsys.readouterr().out
