"""Exercise the installed distribution outside the source checkout."""
from pathlib import Path
from tempfile import TemporaryDirectory
import os,sys,subprocess

CHECK=r"""
import sys
from pathlib import Path
sys.path.insert(0,str(Path.cwd()))
from fastapi.testclient import TestClient
from sqlalchemy import inspect
import main
with TestClient(main.app) as client:
    assert client.get('/').status_code==200
    assert client.get('/api/health').json()['status']=='ok'
    email='test@example.test';password='a-long-test-password'
    registration=client.post('/api/auth/register',json={'email':email,'password':password,'password_confirmation':password})
    assert registration.status_code in (200,201),registration.status_code
    login=client.post('/api/auth/session/login',json={'email':email,'password':password})
    assert login.status_code==200,login.status_code
    assert client.get('/api/auth/session/me').status_code==200
tables=set(inspect(main.db.engine).get_table_names())
assert {'users','jobs','pyweb_personal_tokens','pyweb_paddle_payments','pyweb_active_teams','pyweb_webhook_inbox'}<=tables
main.db.engine.dispose()
"""
def main():
    env={k:v for k,v in os.environ.items() if k in ("PATH","HOME","SYSTEMROOT","LANG","LC_ALL","TMPDIR","TEMP","TMP")}
    env.update(APP_ENV="local",APP_DEBUG="false",DATABASE_URL="sqlite:///database/app.sqlite3")
    with TemporaryDirectory(prefix="pyweb-installed-") as directory:
        root=Path(directory)
        def run(args,cwd):
            subprocess.run([sys.executable,"-I",*args],cwd=cwd,env=env,check=True,timeout=120)
        run(["-m","pyweb.cli","new","smoke"],root)
        project=root/"smoke"
        run(["-m","pyweb.cli","migrate:status"],project)
        run(["-m","pyweb.cli","migrate"],project)
        run(["-m","pyweb.cli","migrate"],project)
        run(["-m","pyweb.cli","migrate:history"],project)
        run(["-c",CHECK],project)
    print("Installed application smoke passed")
if __name__=="__main__":main()
