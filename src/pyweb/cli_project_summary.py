"""Project creation summaries with starter-specific next steps."""
import json
import shlex
import sys
from pathlib import Path
from .cli_presentation import color_enabled, paint
from .cli_tables import clean_cell

def project_summary(root, *, frontend=None, frontend_installed=False):
    root=Path(root)
    npm=(root/"frontend/package.json").is_file()
    spring=(root/"integrations/spring-boot").is_dir()
    commands=["cd "+shlex.quote(str(root)), "pyweb migrate"]
    if npm:
        if not frontend_installed:
            commands.append("cd frontend && npm install && cd ..")
        commands.append("pyweb dev --with-frontend")
    else:
        commands.append("pyweb dev")
    return {"project":str(root),"frontend":frontend or ("npm" if npm else "spring-boot" if spring else "backend"),"frontend_install_requested":bool(frontend_installed and npm),"next_steps":commands,"api_docs":"http://127.0.0.1:8000/docs"}

def show_project_created(root, *, frontend=None, frontend_installed=False, as_json=False, color_mode=None, stream=None):
    stream=sys.stdout if stream is None else stream
    data=project_summary(root,frontend=frontend,frontend_installed=frontend_installed)
    if as_json:
        print(json.dumps(data,ensure_ascii=False),file=stream)
        return data
    color=color_enabled(stream,color_mode)
    print(paint("MSS PayWeb · Project created","1;32",color),file=stream)
    print(file=stream)
    print("  Project     "+clean_cell(data["project"]),file=stream)
    print("  Frontend    "+clean_cell(data["frontend"]),file=stream)
    print(file=stream)
    print(paint("Next steps","1;33",color),file=stream)
    for command in data["next_steps"]:
        print("  "+clean_cell(command),file=stream)
    print(file=stream)
    print("  API documentation: "+data["api_docs"],file=stream)
    if data["frontend"]=="spring-boot":
        print("  See integrations/spring-boot for backend integration instructions.",file=stream)
    print("  Ensure your application environment has the framework dependencies installed.",file=stream)
    return data

def project_starter_kind(root):
    root=Path(root)
    frontend=root/"frontend"
    if (frontend/"package.json").is_file():
        if (frontend/"angular.json").is_file():return "angular"
        if any((frontend/n).is_file() for n in ("next.config.js","next.config.mjs","next.config.ts")):return "next"
        if any((frontend/n).is_file() for n in ("nuxt.config.js","nuxt.config.ts")):return "nuxt"
        return "npm"
    return "spring-boot" if (root/"integrations/spring-boot").is_dir() else "backend"

def project_required_files(root):
    root=Path(root);names=["pyproject.toml"]
    if project_starter_kind(root) in ("angular","next","nuxt","npm"):names.append("frontend/package.json")
    return {name:(root/name).is_file() for name in names}

def project_missing_files(root):
    return tuple(k for k,v in project_required_files(root).items() if not v)

def project_frontend_lockfile(root):
    root=Path(root)/"frontend"
    return tuple(name for name in ("package-lock.json","pnpm-lock.yaml","yarn.lock") if (root/name).is_file())

def project_install_command(root):
    locks=project_frontend_lockfile(root)
    if len(locks)>1:raise ValueError("Ambiguous package manager")
    return {"package-lock.json":("npm","ci"),"pnpm-lock.yaml":("pnpm","install","--frozen-lockfile"),"yarn.lock":("yarn","install")}.get(locks[0],("npm","install")) if locks else ("npm","install")

def project_setup_plan(root,*,frontend_installed=False):
    if type(frontend_installed) is not bool:raise ValueError("Invalid frontend flag")
    root=Path(root);steps=[{"cwd":str(root),"argv":("pyweb","migrate")}]
    npm=project_starter_kind(root) in ("angular","next","nuxt","npm")
    if npm and not frontend_installed:steps.append({"cwd":str(root/"frontend"),"argv":project_install_command(root)})
    steps.append({"cwd":str(root),"argv":("pyweb","dev","--with-frontend") if npm else ("pyweb","dev")})
    return tuple(steps)

def project_setup_report(root,*,frontend_installed=False):
    missing=project_missing_files(root)
    return {"starter":project_starter_kind(root),"ready":not missing,"missing":missing,"steps":project_setup_plan(root,frontend_installed=frontend_installed)}

def project_setup_require(root,**policy):
    report=project_setup_report(root,**policy)
    if not report["ready"]:raise RuntimeError("Project files missing")
    return report

def project_setup_commands(root,**policy):
    return tuple("cd "+shlex.quote(row["cwd"])+" && "+shlex.join(row["argv"]) for row in project_setup_plan(root,**policy))

def project_setup_json(root,**policy):
    return json.dumps(project_setup_report(root,**policy),ensure_ascii=False)


def starter_path_requirements(files=(),directories=()):
    from pathlib import PurePosixPath
    result={}
    for kind,values in (("file",files),("directory",directories)):
        if isinstance(values,str):
            raise ValueError("paths must be a sequence")
        for value in values:
            if not isinstance(value,str) or not value or "\\" in value:
                raise ValueError("invalid relative path")
            path=PurePosixPath(value)
            if path.is_absolute() or ".." in path.parts or str(path)=="." or ":" in value:
                raise ValueError("invalid relative path")
            name=str(path)
            if name in result and result[name]!=kind:
                raise ValueError("conflicting path requirement")
            result[name]=kind
    return result

def starter_path_state(root,name,kind):
    from pathlib import Path
    base=Path(root).resolve()
    path=(base/name).resolve()
    if not path.is_relative_to(base):
        return "outside"
    if not path.exists():
        return "missing"
    return "ready" if (path.is_file() if kind=="file" else path.is_dir()) else "wrong_type"

def starter_readiness(root,*,files=(),directories=()):
    return {name:starter_path_state(root,name,kind) for name,kind in starter_path_requirements(files,directories).items()}

def starter_missing_paths(report):
    return tuple(name for name,state in report.items() if state=="missing")

def starter_invalid_paths(report):
    return tuple(name for name,state in report.items() if state not in ("missing","ready"))

def starter_readiness_summary(report):
    return {"total":len(report),"ready":sum(state=="ready" for state in report.values()),"missing":starter_missing_paths(report),"invalid":starter_invalid_paths(report)}

def require_starter_readiness(report):
    if any(state!="ready" for state in report.values()):
        raise ValueError("starter structure incomplete")
    return report

def starter_readiness_changes(before,after):
    return {name:(before.get(name),after.get(name)) for name in sorted(set(before)|set(after)) if before.get(name)!=after.get(name)}

def starter_readiness_exit_code(report):
    return int(any(state!="ready" for state in report.values()))

def starter_readiness_json(report):
    import json
    return json.dumps({"paths":report,"summary":starter_readiness_summary(report)},sort_keys=True)
