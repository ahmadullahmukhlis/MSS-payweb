"""Conservative disk-space preflight for managed upgrade operations."""
import os
import re
from pathlib import Path
from shutil import disk_usage

def check_upgrade_space(root,kind,changes,*,extra_backups=()):
    from .upgrade_backups import backup_directory
    root=Path(root).resolve(strict=True)
    reserve=os.getenv("PYWEB_BACKUP_FREE_RESERVE_BYTES","16777216")
    if not re.fullmatch(r"[0-9]{1,12}",reserve):
        raise ValueError("PYWEB_BACKUP_FREE_RESERVE_BYTES must be a non-negative integer")
    reserve=int(reserve)
    requirements={}
    def account(path,amount):
        existing=path
        while not existing.exists():
            if existing.is_symlink():raise ValueError("Refusing symlinked upgrade storage")
            existing=existing.parent
        if existing.is_symlink():raise ValueError("Refusing symlinked upgrade storage")
        device=existing.stat().st_dev
        entry=requirements.setdefault(device,{"path":existing,"bytes":0})
        entry["bytes"]+=amount
    backup=backup_directory(root,kind)
    saved=set()
    for destination,content in changes.items():
        destination=Path(destination)
        if not destination.resolve().is_relative_to(root):
            raise ValueError("Upgrade destination escapes project")
        if destination.is_symlink():raise ValueError("Refusing symlinked upgrade destination")
        if destination.exists():
            if not destination.is_file():raise ValueError("Invalid upgrade destination")
            saved.add(destination)
            account(backup,destination.stat().st_size+4096)
        # Allow for a full replacement even when the existing file is smaller.
        account(destination.parent,len(content)+4096)
    for path in extra_backups:
        path=Path(path)
        if path not in saved:
            if path.is_symlink() or not path.is_file() or not path.resolve().is_relative_to(root):
                raise ValueError("Invalid extra backup file")
            account(backup,path.stat().st_size+4096)
    account(backup,4096+1024*len(changes))
    report=[]
    for entry in requirements.values():
        free=disk_usage(entry["path"]).free
        needed=entry["bytes"]+reserve
        if free<needed:
            raise ValueError(f"Insufficient free disk space: need {needed} bytes, available {free} bytes at {entry['path']}")
        report.append({"path":str(entry["path"]),"required_bytes":needed,"free_bytes":free})
    return report
