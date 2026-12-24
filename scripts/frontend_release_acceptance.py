"""Build and browser-check a fresh generated frontend in an isolated temporary project."""
import argparse
import os
from pathlib import Path
import socket
import subprocess
import sys
import tempfile
import time
from urllib.request import urlopen

from pyweb.scaffold import frontend

STARTERS = ("angular", "react", "vue", "svelte", "vanilla", "next", "nuxt")
ROOT = Path(__file__).resolve().parents[1]


def run(kind):
    with tempfile.TemporaryDirectory(prefix="pyweb-frontend-") as directory:
        root = Path(directory)
        frontend(root, kind)
        target = root / "frontend"
        env = {**os.environ, "CI": "true", "NEXT_TELEMETRY_DISABLED": "1", "NUXT_TELEMETRY_DISABLED": "1"}
        subprocess.run(["npm", "install", "--no-audit", "--no-fund"], cwd=target, env=env, check=True, timeout=900)
        subprocess.run(["npm", "run", "build"], cwd=target, env=env, check=True, timeout=900)
        with socket.socket() as sock:
            sock.bind(("127.0.0.1", 0))
            port = sock.getsockname()[1]
        if kind == "angular":
            candidates = list((target / "dist").glob("**/index.html"))
            if not candidates:
                raise RuntimeError("Angular build output not found")
            command = [sys.executable, "-m", "http.server", str(port), "--bind", "127.0.0.1", "--directory", str(candidates[0].parent)]
        elif kind == "next":
            command = ["node", "node_modules/next/dist/bin/next", "start", "--hostname", "127.0.0.1", "--port", str(port)]
        elif kind == "nuxt":
            command = ["node", ".output/server/index.mjs"]
            env.update(HOST="127.0.0.1", PORT=str(port))
        else:
            command = [sys.executable, "-m", "http.server", str(port), "--bind", "127.0.0.1", "--directory", str(target / "dist")]
        url = f"http://127.0.0.1:{port}"
        with (root / "server.log").open("w+") as log:
            server = subprocess.Popen(command, cwd=target, env=env, stdout=log, stderr=subprocess.STDOUT)
            try:
                for _ in range(120):
                    if server.poll() is not None:
                        raise RuntimeError("Frontend server exited")
                    try:
                        with urlopen(url, timeout=2) as response:
                            if response.status == 200:
                                break
                    except OSError:
                        time.sleep(1)
                else:
                    raise RuntimeError("Frontend server did not become ready")
                for script in ("frontend_component_contract.py", "frontend_auth_contract.py", "frontend_auth_pages_contract.py", "frontend_database_contract.py", "frontend_widget_contract.py", "frontend_gateway_layout_contract.py", "frontend_record_details_contract.py", "frontend_dynamic_form_contract.py", "frontend_specialized_fields_contract.py"):
                    subprocess.run([sys.executable, str(ROOT / "scripts" / script), url], check=True, timeout=180)
                print(f"PASS: {kind} build and browser contracts", flush=True)
            except BaseException:
                log.seek(0)
                print(log.read(), file=sys.stderr)
                raise
            finally:
                server.terminate()
                try:
                    server.wait(timeout=10)
                except subprocess.TimeoutExpired:
                    server.kill()
                    server.wait()


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("starter", choices=(*STARTERS, "all"))
    args = parser.parse_args()
    for kind in STARTERS if args.starter == "all" else (args.starter,):
        run(kind)


if __name__ == "__main__":
    main()
