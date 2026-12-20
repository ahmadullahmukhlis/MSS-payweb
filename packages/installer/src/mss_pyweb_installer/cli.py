"""Project generation into an explicitly selected directory."""
import argparse
from pathlib import Path
from pyweb.project_installer import install
from pyweb.scaffold import FRONTENDS

def main(argv=None):
    parser=argparse.ArgumentParser(prog="pyweb-installer",description="Create a new MSS PyWeb project")
    sub=parser.add_subparsers(dest="command",required=True)
    new=sub.add_parser("new",help="Generate an application")
    new.add_argument("name")
    new.add_argument("--parent",type=Path,default=Path.cwd())
    new.add_argument("--frontend",choices=FRONTENDS,default="html")
    new.add_argument("--install-frontend",action="store_true")
    sub.add_parser("frontends",help="List supported starter kits")
    args=parser.parse_args(argv)
    if args.command=="frontends":
        for name in FRONTENDS:print(name)
        return 0
    try:
        root=install(args.parent,args.name,kind=args.frontend,install_frontend=args.install_frontend)
    except (ValueError,OSError):
        print("Project creation failed. Check the project name, parent directory and existing files.",file=__import__("sys").stderr)
        return 1
    print("Project created:",root)
    return 0
if __name__=="__main__":raise SystemExit(main())
