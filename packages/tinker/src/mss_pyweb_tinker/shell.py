"""Local developer REPL. Never expose this console through HTTP."""
import argparse
import code
import importlib.util
import sys
from pathlib import Path
from pyweb.database import Model
from pyweb.migrations import Migrator

def namespace(root):
    root=Path(root).resolve(strict=True)
    path=root/"main.py"
    if not path.is_file() or path.is_symlink():raise ValueError("Expected trusted PyWeb project main.py")
    spec=importlib.util.spec_from_file_location("_pyweb_tinker_project",path)
    module=importlib.util.module_from_spec(spec)
    sys.path.insert(0,str(root))
    try:
        spec.loader.exec_module(module)
    finally:sys.path.pop(0)
    app=getattr(module,"app",None)
    db=getattr(module,"db",None)
    result={"app":app,"db":db,"Model":Model,"project":module}
    if db is not None:result["migrator"]=Migrator(db,root/"database/migrations")
    return result

def main(argv=None):
    parser=argparse.ArgumentParser(prog="pyweb-tinker")
    parser.add_argument("--project",type=Path,default=Path.cwd())
    args=parser.parse_args(argv)
    try:scope=namespace(args.project)
    except (ValueError,OSError):
        print("Cannot open project. Select a trusted PyWeb application directory.",file=sys.stderr)
        return 1
    # Project-local imports remain available throughout the interactive session.
    sys.path.insert(0,str(args.project.resolve()))
    try:code.interact(banner="MSS PyWeb Tinker — local Python console",local=scope)
    finally:sys.path.pop(0)
    return 0
if __name__=="__main__":raise SystemExit(main())
