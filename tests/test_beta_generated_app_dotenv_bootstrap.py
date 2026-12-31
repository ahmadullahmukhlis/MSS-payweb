import os
from pathlib import Path
import subprocess
import sys
from pyweb.scaffold import new_project


def test_generated_app_uses_dotenv_without_overriding_environment(tmp_path,monkeypatch):
    monkeypatch.chdir(tmp_path)
    root=new_project("beta_app","api").resolve()
    env_file=root/".env"
    env_file.write_text(env_file.read_text(encoding="utf-8").replace("APP_NAME=PyWeb","APP_NAME=from-file"),encoding="utf-8")
    env={k:v for k,v in os.environ.items() if not k.startswith(("APP_","PYWEB_","MAIL_","GOOGLE_OAUTH_","GITHUB_OAUTH_")) and k not in ("DATABASE_URL","CORS_ORIGINS","PASSWORD_RESET_URL","PYTHON_DOTENV_DISABLED")}
    env["APP_NAME"]="from-process"
    env["PYTHONPATH"]=os.pathsep.join([str(Path(__file__).resolve().parents[1]/"src"),env.get("PYTHONPATH","")])
    code="import os,main; assert main.key; assert os.environ['APP_KEY']==main.key; assert main.settings.name=='from-process'"
    subprocess.run([sys.executable,"-c",code],cwd=root,env=env,check=True,timeout=60)
