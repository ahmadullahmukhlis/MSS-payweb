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
        async with httpx.AsyncClient(transport=httpx.ASGITransport(app=main.app),base_url="http://testserver") as client:
            response=await client.get("/api/health")
            response.raise_for_status()
            assert response.json()=={"status":"ok","framework":"PyWeb"}, response.text

asyncio.run(check())
"""


def clean_environment(environment):
    prefixes=("APP_","PYWEB_","MAIL_","GOOGLE_OAUTH_","GITHUB_OAUTH_")
    excluded={"DATABASE_URL","CORS_ORIGINS","PASSWORD_RESET_URL","PYTHON_DOTENV_DISABLED","PYTHONPATH","PYTHONHOME"}
    return {k:v for k,v in environment.items() if k not in excluded and not k.startswith(prefixes)}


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
