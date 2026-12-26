"""Manage framework upgrade snapshots without touching live application files."""
from pathlib import Path
from tempfile import mkdtemp
from shutil import rmtree
import re

KINDS=("frontend","backend")

def backup_directory(root,kind,*,create=False):
    if kind not in KINDS:raise ValueError("Invalid backup type")
    root=Path(root).resolve(strict=True)
    directory=root
    for segment in (".mss","backups",kind):
        directory=directory/segment
        if directory.is_symlink():raise ValueError("Refusing symlinked backup directory")
        if create:directory.mkdir(mode=0o700,exist_ok=True)
        if directory.exists() and not directory.is_dir():raise ValueError("Invalid backup directory")
    return directory

def create_backup(root,kind):
    directory=backup_directory(root,kind,create=True)
    # Ignore snapshots even for projects whose root gitignore predates this feature.
    ignore=directory.parent/".gitignore"
    if ignore.is_symlink():raise ValueError("Refusing symlinked backup ignore file")
    if not ignore.exists():
        try:
            with ignore.open("x",encoding="utf-8") as stream:stream.write("*\n!.gitignore\n")
        except FileExistsError:pass
    return Path(mkdtemp(prefix=kind+"-backup-",dir=directory))

def complete_backup(path):
    path=Path(path)
    with (path/".mss-complete").open("x",encoding="utf-8") as stream:
        stream.write("1\n")

def list_backups(root,kind=None):
    if kind is not None and kind not in KINDS:raise ValueError("Invalid backup type")
    records=[]
    for category in ((kind,) if kind else KINDS):
        directory=backup_directory(root,category)
        if not directory.exists():continue
        for path in directory.iterdir():
            if path.is_symlink() or not path.is_dir() or not re.fullmatch(category+r"-backup-[a-zA-Z0-9_-]+",path.name):continue
            marker=path/".mss-complete"
            records.append({"kind":category,"path":str(path),"completed":marker.is_file() and not marker.is_symlink(),"modified":path.stat().st_mtime_ns})
    return sorted(records,key=lambda row:(row["modified"],row["path"]),reverse=True)

def prune_backups(root,*,keep=3,kind=None,apply=False):
    if type(keep) is not int or keep<1 or type(apply) is not bool:raise ValueError("Keep at least one completed backup")
    counts={category:0 for category in KINDS}
    removed=[]
    for row in list_backups(root,kind):
        if not row["completed"]:continue
        category=row["kind"];counts[category]+=1
        if counts[category]<=keep:continue
        path=Path(row["path"])
        if apply:
            directory=backup_directory(root,category)
            marker=path/".mss-complete"
            if path.parent!=directory or path.is_symlink() or not marker.is_file() or marker.is_symlink():raise ValueError("Backup changed during pruning")
            rmtree(path)
        removed.append(str(path))
    return removed
