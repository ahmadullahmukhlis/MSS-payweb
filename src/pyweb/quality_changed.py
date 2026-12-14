"""Run existing quality tooling against tracked changed Python files."""
from pathlib import Path
import subprocess
from .quality import run_quality
def changed(root,*,base="HEAD",runner=subprocess.run):
    root=Path(root).resolve(strict=True)
    import re
    if not isinstance(base,str) or not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9_./~^@-]{0,199}",base) or ".." in base:raise ValueError("Invalid revision")
    args=["git","diff","--name-only","-z","--diff-filter=ACMR",base,"--"]
    result=runner(args,cwd=root,check=True,capture_output=True,timeout=20)
    if len(result.stdout)>1048576:raise ValueError("Changed file inventory too large")
    paths=[]
    for raw in result.stdout.split(b"\0"):
        if not raw:continue
        name=raw.decode("utf-8")
        path=(root/name).resolve()
        if not path.is_relative_to(root):raise ValueError("Path outside project")
        if path.is_file() and path.suffix in (".py",".pyi"):paths.append(path.relative_to(root).as_posix())
    if len(paths)>1000:raise ValueError("Too many changed files")
    return tuple(dict.fromkeys(paths))
def quality_changed(root,*,base="HEAD",mode="check",fix=False):
    paths=changed(root,base=base)
    if not paths:return 0
    return run_quality(mode,root=root,paths=paths,fix=fix)
