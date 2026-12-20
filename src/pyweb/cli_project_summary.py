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
