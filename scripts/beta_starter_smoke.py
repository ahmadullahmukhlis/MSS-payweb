"""Verify fresh PyWeb starter applications against the installed framework.

Run with the desired wheel installed. Add --npm-build to verify real npm builds.
No existing project directories or databases are modified.
"""
import argparse
import os
from pathlib import Path
import subprocess
import sys
import tempfile

STARTERS=("angular","next","nuxt")
ASSETS=("mss-workspace.js","mss-workspace.css","mss-config.js","mss-logo.png")
CLI=(sys.executable,"-I","-c","from pyweb.cli import main; raise SystemExit(main())")
HEALTH_CHECK="""
import asyncio
import os
import sys
from pathlib import Path
import httpx
sys.path.insert(0,str(Path.cwd()))
import main

async def check():
    assert main.key and main.key == os.environ.get("APP_KEY"), "Missing generated encryption key"
    async with main.app.router.lifespan_context(main.app):
        async with httpx.AsyncClient(transport=httpx.ASGITransport(app=main.app),base_url="https://testserver") as client:
            response=await client.get("/api/health")
            response.raise_for_status()
            assert response.json()=={"status":"ok","framework":"PyWeb"}, response.text
            credentials={"email":"beta-smoke@example.test","password":"Beta-smoke-passphrase-2027!"}
            assert (await client.get("/api/auth/me")).status_code==401
            registration=await client.post("/api/auth/register",json=credentials)
            assert registration.status_code==201, registration.status_code
            token=registration.json()["access_token"]
            assert isinstance(token,str) and len(token)==43
            assert registration.json()["token_type"]=="bearer"
            assert registration.headers.get("cache-control")=="no-store"
            headers={"Authorization":"Bearer "+token}
            profile=await client.get("/api/auth/me",headers=headers)
            assert profile.status_code==200, profile.status_code
            assert profile.json()["email"]==credentials["email"]
            assert "password_hash" not in profile.json()
            duplicate=await client.post("/api/auth/register",json=credentials)
            assert duplicate.status_code==409, duplicate.status_code
            wrong=await client.post("/api/auth/login",json={**credentials,"password":"incorrect-password"})
            assert wrong.status_code==401, wrong.status_code
            logout=await client.post("/api/auth/logout",headers=headers)
            assert logout.status_code==204, logout.status_code
            assert (await client.get("/api/auth/me",headers=headers)).status_code==401
            login=await client.post("/api/auth/login",json=credentials)
            assert login.status_code==200, login.status_code
            fresh=login.json()["access_token"]
            assert fresh!=token
            assert (await client.get("/api/auth/me",headers={"Authorization":"Bearer "+fresh})).status_code==200
            session=await client.post("/api/auth/session/login",json=credentials)
            assert session.status_code==200, session.status_code
            csrf=session.json()["csrf_token"]
            assert isinstance(csrf,str) and len(csrf)==43
            cookie=session.headers["set-cookie"].lower()
            assert "httponly" in cookie and "samesite=strict" in cookie
            assert "access_token" not in session.json()
            session_profile=await client.get("/api/auth/session/me")
            assert session_profile.status_code==200
            assert session_profile.json()["email"]==credentials["email"]
            if main.auth.spa_sessions:
                restored=await client.get("/api/auth/session/restore")
                assert restored.status_code==200
                assert restored.json()["csrf_token"]==csrf
                assert restored.json()["user"]["email"]==credentials["email"]
            assert (await client.post("/api/auth/session/logout")).status_code==403
            assert (await client.post("/api/auth/session/logout",headers={"X-CSRF-Token":"x"*43})).status_code==403
            assert (await client.get("/api/auth/session/me")).status_code==200
            assert (await client.post("/api/auth/session/logout",headers={"X-CSRF-Token":csrf})).status_code==204
            assert (await client.get("/api/auth/session/me")).status_code==401

asyncio.run(check())
"""


def clean_environment(environment):
    # Keep toolchain and OS configuration, but never inherit database or app
    # credentials. Generated projects own their local dotenv configuration.
    allowed={"PATH","HOME","USERPROFILE","SYSTEMROOT","WINDIR","LANG","LC_ALL",
             "TMPDIR","TEMP","TMP","COMSPEC","PATHEXT","APPDATA","LOCALAPPDATA",
             "XDG_CACHE_HOME","XDG_CONFIG_HOME","SSL_CERT_FILE","SSL_CERT_DIR"}
    return {k:v for k,v in environment.items() if k.upper() in allowed or k.startswith("LC_")}


def check_assets(project):
    public=project/"frontend"/"public"
    for name in ASSETS:
        asset=public/name
        if not asset.is_file() or asset.stat().st_size==0:
            raise RuntimeError("Missing or empty starter asset: "+str(asset))


def run(command,cwd,env,timeout=180):
    print("+", " ".join(command[:2]), flush=True)
    subprocess.run(command,cwd=cwd,env=env,check=True,timeout=timeout)


def smoke(kind,root,env,*,npm_build=False):
    name="beta_"+kind
    run([*CLI,"new",name,"--frontend",kind],root,env)
    project=root/name
    check_assets(project)
    run([*CLI,"migrate"],project,env)
    run([*CLI,"migrate"],project,env)
    run([sys.executable,"-I","-c",HEALTH_CHECK],project,env)
    if npm_build:
        frontend=project/"frontend"
        run(["npm","install","--no-audit","--no-fund"],frontend,env,timeout=900)
        run(["npm","run","build"],frontend,env,timeout=900)
    print(kind+": PASS",flush=True)


def main(argv=None):
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--frontend",action="append",choices=STARTERS)
    parser.add_argument("--npm-build",action="store_true")
    parser.add_argument("--expected-version")
    args=parser.parse_args(argv)
    from importlib.metadata import version
    from pyweb import __version__
    installed=version("mss-pyweb")
    if installed!=__version__ or (args.expected_version and installed!=args.expected_version):
        raise RuntimeError(f"Unexpected package version: metadata={installed}, module={__version__}, expected={args.expected_version}")
    env=clean_environment(os.environ)
    selected=tuple(dict.fromkeys(args.frontend or STARTERS))
    with tempfile.TemporaryDirectory(prefix="pyweb-beta-smoke-") as folder:
        for kind in selected:
            smoke(kind,Path(folder),env,npm_build=args.npm_build)
    print(f"Verified {len(selected)} fresh starter(s) with PyWeb {installed}; npm builds: {args.npm_build}")
    return 0


if __name__=="__main__":
    raise SystemExit(main())
