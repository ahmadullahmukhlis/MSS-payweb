import json
from io import StringIO
from pyweb.cli_project_summary import project_summary, show_project_created

def test_backend_steps(tmp_path):
    data=project_summary(tmp_path,frontend="html")
    assert data["next_steps"][-2:]==["pyweb migrate","pyweb dev"]
    assert data["frontend"]=="html"

def test_npm_steps(tmp_path):
    (tmp_path/"frontend").mkdir()
    (tmp_path/"frontend/package.json").write_text("{}")
    data=project_summary(tmp_path,frontend="react")
    assert "cd frontend && npm install && cd .." in data["next_steps"]
    assert data["next_steps"][-1]=="pyweb dev --with-frontend"
    assert "npm install" not in " ".join(project_summary(tmp_path,frontend_installed=True)["next_steps"])

def test_json(tmp_path):
    stream=StringIO()
    show_project_created(tmp_path,frontend="api",as_json=True,stream=stream)
    assert json.loads(stream.getvalue())["frontend"]=="api"

def test_cli_new_json(tmp_path,monkeypatch,capsys):
    from pyweb.cli import main
    monkeypatch.chdir(tmp_path)
    assert main(["new","example","--frontend","api","--json"])==0
    result=json.loads(capsys.readouterr().out)
    assert result["project"]=="example"
    assert (tmp_path/"example/main.py").is_file()
