from io import StringIO
import json
from cryptography.fernet import Fernet
from pyweb.cli_environment_check import environment_checks, show_environment_report

def valid():
    return {"APP_NAME":"Example","APP_ENV":"local","APP_DEBUG":"false","DATABASE_URL":"sqlite:///example.sqlite","APP_KEY":Fernet.generate_key().decode()}

def test_valid(tmp_path):
    path=tmp_path/".env"
    path.write_text("\n".join(f"{k}={v}" for k,v in valid().items()))
    path.chmod(0o600)
    assert environment_checks(tmp_path,environ={})==[]

def test_missing_and_invalid(tmp_path):
    env=valid()
    env.update(APP_DEBUG="secret-invalid",APP_KEY="secret-key",DATABASE_URL="secret-url",GOOGLE_OAUTH_CLIENT_ID="secret-id")
    issues=environment_checks(tmp_path,environ=env)
    codes={i["code"] for i in issues}
    assert {"env_missing","app_debug","app_key","database_url","google_oauth"}<=codes
    assert "secret-" not in json.dumps(issues)

def test_process_override(tmp_path):
    path=tmp_path/".env"
    path.write_text("APP_DEBUG=wrong")
    path.chmod(0o600)
    assert environment_checks(tmp_path,environ=valid())==[]

def test_symlink(tmp_path):
    (tmp_path/".env").symlink_to(tmp_path/"missing")
    assert any(i["code"]=="env_file" for i in environment_checks(tmp_path,environ=valid()))

def test_cli_json(tmp_path,monkeypatch,capsys):
    from pyweb.cli import main
    monkeypatch.chdir(tmp_path)
    (tmp_path/"main.py").write_text("")
    for key,value in valid().items():monkeypatch.setenv(key,value)
    assert main(["env:check","--json","--strict"])==1
    data=json.loads(capsys.readouterr().out)
    assert data["warnings"]>=1
    assert data["independent_review_required"] is True
