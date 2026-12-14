"""Explicit ecosystem tooling for application maintainers."""
import argparse
from pathlib import Path
from .service_schema_installation import install_tables
from .sanctum import ScopedToken
from .passport_machine import MachineGrant
from .jetstream import ActiveTeam
from .persistent_webhook_inbox import InboxEvent

def schemas(name):
    groups={"sanctum":(ScopedToken,),"passport":(MachineGrant,),"jetstream":(ActiveTeam,),"converse":(InboxEvent,)}
    if name not in groups:raise ValueError("Unknown schema group")
    return groups[name]

def install_schema(db,name):
    return install_tables(db,schemas(name))

def export_routes(app,output,names):
    from .wayfinder import generate_typescript
    target=Path(output)
    if target.suffix!=".ts":raise ValueError("Expected TypeScript output")
    source=generate_typescript(app,names=names)
    with target.open("x",encoding="utf-8") as stream:stream.write(source)
    return target

def main(argv=None):
    parser=argparse.ArgumentParser(prog="pyweb-ecosystem")
    sub=parser.add_subparsers(dest="command",required=True)
    p=sub.add_parser("echo:install");p.add_argument("directory",type=Path)
    p=sub.add_parser("schema:install");p.add_argument("group",choices=("sanctum","passport","jetstream","converse"))
    p=sub.add_parser("wayfinder:generate");p.add_argument("output",type=Path);p.add_argument("names",nargs="+")
    p=sub.add_parser("project:install");p.add_argument("parent",type=Path);p.add_argument("name")
    from .scaffold import FRONTENDS
    p.add_argument("--frontend",choices=FRONTENDS,default="html")
    args=parser.parse_args(argv)
    if args.command=="echo:install":
        from .echo_client import install_echo
        print(install_echo(args.directory))
    elif args.command=="project:install":
        from .project_installer import install
        print(install(args.parent,args.name,kind=args.frontend))
    else:
        from .cli import project
        module=project()
        if args.command=="schema:install":print("\n".join(install_schema(module.db,args.group)))
        else:print(export_routes(module.app,args.output,args.names))
    return 0

if __name__=="__main__":raise SystemExit(main())
