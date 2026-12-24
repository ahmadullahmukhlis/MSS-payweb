"""Read-only lint reports for trusted project roots and Ruff executables."""
from collections import Counter
from pathlib import Path
import json
import re

from .process_bounded_capture import capture_command
from .http_json_body_strict import decode_strict_json


def _inside(root,value,*,exists=True):
    path=(root/value).resolve(strict=exists)
    if not path.is_relative_to(root):
        raise ValueError("Path outside project")
    return path


def _location(value):
    if (not isinstance(value,dict) or any(type(value.get(k)) is not int
            or not 1<=value[k]<=2**31-1 for k in ("row","column"))):
        raise ValueError("Invalid diagnostic location")
    return (value["row"],value["column"])


def parse_diagnostics(raw,root,*,maximum=10000,max_bytes=4194304):
    if type(maximum) is not int or not 1<=maximum<=100000:
        raise ValueError("Invalid diagnostic budget")
    root=Path(root).resolve(strict=True)
    values=decode_strict_json(raw,max_bytes=max_bytes)
    if not isinstance(values,list) or len(values)>maximum:
        raise ValueError("Invalid diagnostic inventory")
    rows=[]
    for value in values:
        if not isinstance(value,dict):
            raise ValueError("Invalid diagnostic")
        code,path,message=(value.get(k) for k in ("code","filename","message"))
        if (not isinstance(code,str) or not re.fullmatch(r"[A-Z][A-Z0-9]{0,15}",code)
                or not isinstance(path,str) or not 1<=len(path)<=4096
                or not isinstance(message,str) or not 1<=len(message)<=4096
                or any(ord(c)<32 and c not in "\t\n" or ord(c)==127 for c in message)):
            raise ValueError("Invalid diagnostic")
        relative=_inside(root,path,exists=False).relative_to(root).as_posix()
        start=_location(value.get("location"))
        end=_location(value.get("end_location"))
        if end<start:
            raise ValueError("Invalid diagnostic range")
        fix=value.get("fix")
        if fix is not None and not isinstance(fix,dict):
            raise ValueError("Invalid diagnostic fix")
        rows.append({"path":relative,"code":code,"message":message,
                     "row":start[0],"column":start[1],"end_row":end[0],
                     "end_column":end[1],"fixable":fix is not None})
    return sorted(rows,key=lambda r:(r["path"],r["row"],r["column"],r["code"],r["message"],
                                     r["end_row"],r["end_column"],r["fixable"]))


def quality_report(root,*,executable,paths=(),config=None,timeout=60,
                   max_bytes=4194304,maximum=10000,capture=capture_command):
    """Execute Ruff without fixes; no shell, no inherited environment."""
    root=Path(root).resolve(strict=True)
    executable=Path(executable)
    if not executable.is_absolute() or not executable.is_file():
        raise ValueError("Explicit Ruff executable required")
    if not (root/"pyproject.toml").is_file():
        raise ValueError("Expected Python project")
    if not isinstance(paths,(tuple,list)) or len(paths)>100:
        raise ValueError("Invalid quality targets")
    targets=tuple(dict.fromkeys(str(_inside(root,p)) for p in (paths or (".",))))
    options=["--output-format","json","--force-exclude","--no-cache","--no-fix","--no-fix-only","--no-unsafe-fixes"]
    if config is not None:
        path=_inside(root,config)
        if not path.is_file() or path.name not in ("ruff.toml",".ruff.toml","pyproject.toml"):
            raise ValueError("Invalid Ruff configuration")
        options.extend(["--config",str(path)])
    if not callable(capture):
        raise TypeError("Expected capture runner")
    if type(max_bytes) is not int or not 1<=max_bytes<=16777216:
        raise ValueError("Invalid output budget")
    result=capture([str(executable),"check",*options,"--",*targets],cwd=root,root=root,
                   allowed=[str(executable)],timeout=timeout,max_output_bytes=max_bytes)
    if result.returncode not in (0,1):
        raise RuntimeError("Ruff execution failed")
    rows=parse_diagnostics(result.stdout,root,maximum=maximum,max_bytes=max_bytes)
    if (result.returncode==0)!= (not rows):
        raise ValueError("Inconsistent Ruff exit status")
    return {"success":not rows,"diagnostics":rows,"total":len(rows),
            "fixable":sum(r["fixable"] for r in rows),
            "by_code":dict(sorted(Counter(r["code"] for r in rows).items()))}


def report_json(report):
    """Stable JSON output suitable for CI artifacts; diagnostic messages can contain source details."""
    return json.dumps(report,ensure_ascii=False,sort_keys=True,separators=(",",":"))
