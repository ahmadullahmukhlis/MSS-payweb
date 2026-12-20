"""Local application information without importing project code or exposing secrets."""
import json
import platform
import sys
from pathlib import Path
from importlib.metadata import version, PackageNotFoundError
from .cli_presentation import color_enabled, paint
from .cli_tables import clean_cell

def installed_version(name):
    try:
        return version(name)
    except PackageNotFoundError:
        return "Not installed"

def application_information(root, framework_version):
    root=Path(root)
    project=(root/"main.py").is_file()
    return {
        "Environment": {
            "Framework": "MSS PayWeb",
            "Version": framework_version,
            "Python": platform.python_version(),
            "Platform": platform.system()+" "+platform.machine(),
            "Virtual environment": "Yes" if sys.prefix != sys.base_prefix else "No",
        },
        "Application": {
            "Project detected": "Yes" if project else "No",
            "Environment file": "Present" if project and (root/".env").is_file() else "Not found",
            "Migration directory": "Present" if project and (root/"database/migrations").is_dir() else "Not found",
            "Frontend": "Present" if project and (root/"frontend/package.json").is_file() else "Not found",
        },
        "Dependencies": {
            name: installed_version(name) for name in ("fastapi","sqlalchemy","alembic","pydantic","uvicorn")
        },
    }

def show_about(root, framework_version, *, section=None, as_json=False, color_mode=None, stream=None):
    stream=sys.stdout if stream is None else stream
    data=application_information(root,framework_version)
    if section:
        data={name:values for name,values in data.items() if name.casefold()==section.casefold()}
        if not data:
            raise ValueError("Unknown application information section")
    if as_json:
        print(json.dumps(data,ensure_ascii=False),file=stream)
        return
    color=color_enabled(stream,color_mode)
    print(paint("MSS PayWeb · Application information","1;32",color),file=stream)
    for name,values in data.items():
        print(file=stream)
        print(paint(name,"1;33",color),file=stream)
        width=max(map(len,values))+3
        for key,value in values.items():
            print("  "+key.ljust(width)+clean_cell(value),file=stream)
