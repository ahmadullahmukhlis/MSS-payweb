import importlib
from pathlib import Path
import pytest
@pytest.fixture
def cli(monkeypatch):
    monkeypatch.syspath_prepend(str(Path(__file__).resolve().parents[1]/"packages/installer/src"))
    return importlib.import_module("mss_pyweb_installer.cli")
def test_list(cli,capsys):
    assert cli.main(["frontends"])==0
    assert "html" in capsys.readouterr().out.splitlines()
def test_arguments(cli,monkeypatch,tmp_path):
    calls=[]
    def install(parent,name,**kw):
        calls.append((parent,name,kw));return parent/name
    monkeypatch.setattr(cli,"install",install)
    assert cli.main(["new","shop","--parent",str(tmp_path)])==0
    assert calls==[(tmp_path,"shop",{"kind":"html","install_frontend":False})]
def test_install_flag(cli,monkeypatch,tmp_path):
    calls=[]
    monkeypatch.setattr(cli,"install",lambda *a,**kw:calls.append(kw) or tmp_path)
    assert cli.main(["new","shop","--install-frontend"])==0
    assert calls[0]["install_frontend"] is True
def test_generate(cli,tmp_path):
    assert cli.main(["new","shop","--parent",str(tmp_path)])==0
    assert (tmp_path/"shop"/"main.py").is_file()
def test_env(cli,tmp_path):
    assert cli.main(["new","shop","--parent",str(tmp_path)])==0
    env=tmp_path/"shop"/".env"
    assert env.is_file() and env.stat().st_mode&0o077==0
def test_existing(cli,tmp_path):
    target=tmp_path/"shop";target.mkdir();(target/"marker").write_text("keep")
    assert cli.main(["new","shop","--parent",str(tmp_path)])==1
    assert (target/"marker").read_text()=="keep"
def test_traversal(cli,tmp_path):
    assert cli.main(["new","../shop","--parent",str(tmp_path)])==1
def test_bad_frontend(cli):
    with pytest.raises(SystemExit) as e:cli.main(["new","shop","--frontend","unknown"])
    assert e.value.code==2
def test_missing_name(cli):
    with pytest.raises(SystemExit) as e:cli.main(["new"])
    assert e.value.code==2
def test_safe_error(cli,monkeypatch,capsys):
    def fail(*a,**kw):raise OSError("secret")
    monkeypatch.setattr(cli,"install",fail)
    assert cli.main(["new","shop"])==1
    assert "secret" not in capsys.readouterr().err
