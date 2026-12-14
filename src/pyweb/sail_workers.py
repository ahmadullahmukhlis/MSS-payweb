"""Development-only worker services reusing a generated application's configuration."""
import json
from pathlib import Path
from .docker_dev import COMPOSE

def overlay(root,*,workers=1,scheduler=False):
    if type(workers) is not int or not 1<=workers<=8 or type(scheduler) is not bool:raise ValueError("Invalid worker settings")
    root=Path(root).resolve(strict=True)
    source=root/COMPOSE
    if not source.is_file() or source.is_symlink():raise ValueError("Initialize the development stack")
    config=json.loads(source.read_text(encoding="utf-8"))
    app=config.get("services",{}).get("app")
    if not isinstance(app,dict) or not isinstance(app.get("build"),dict) or app["build"].get("context")!="./pyweb-docker":raise ValueError("Expected generated app service")
    common={key:app[key] for key in ("build","working_dir","user","volumes","environment","depends_on") if key in app}
    services={f"worker-{n+1}":{**common,"command":["pyweb","queue:work"],"restart":"unless-stopped"} for n in range(workers)}
    if scheduler:services["scheduler"]={**common,"command":["pyweb","schedule:work"],"restart":"unless-stopped"}
    return {"services":services}
def write(root,**options):
    target=Path(root).resolve(strict=True)/"compose.workers.json"
    content=json.dumps(overlay(root,**options),indent=2)+"\n"
    with target.open("x",encoding="utf-8") as stream:stream.write(content)
    return target
