"""Conservative disk-space preflight for managed upgrade operations."""
import os
import re
from pathlib import Path
from shutil import disk_usage

def _allocation_unit(path):
    """Use the filesystem fragment size where available, with a portable fallback."""
    statvfs=getattr(os,"statvfs",None)
    if statvfs is None:return 4096
    info=statvfs(path)
    return max(4096,info.f_frsize or info.f_bsize)


def check_upgrade_space(root,kind,changes,*,extra_backups=()):
    from .upgrade_backups import backup_directory,_redirected
    root=Path(root).resolve(strict=True)
    reserve=os.getenv("PYWEB_BACKUP_FREE_RESERVE_BYTES","16777216")
    if not re.fullmatch(r"[0-9]{1,12}",reserve):
        raise ValueError("PYWEB_BACKUP_FREE_RESERVE_BYTES must be a non-negative integer")
    reserve=int(reserve)
    requirements={}
    def checked(path):
        path=Path(path)
        if not path.is_absolute():path=root/path
        if not path.is_relative_to(root) or ".." in path.relative_to(root).parts or not path.resolve().is_relative_to(root):
            raise ValueError("Upgrade destination escapes project")
        for part in (path,*path.parents):
            if part==root:break
            if _redirected(part):raise ValueError("Refusing symlinked or redirected upgrade storage")
        return path
    def account(path,amount):
        existing=checked(path)
        while not existing.exists():
            if existing.is_symlink():raise ValueError("Refusing symlinked upgrade storage")
            existing=existing.parent
        if not existing.is_dir():raise ValueError("Invalid upgrade storage directory")
        device=existing.stat().st_dev
        entry=requirements.setdefault(device,{"path":existing,"bytes":0,"allocation_unit":_allocation_unit(existing)})
        unit=entry["allocation_unit"]
        entry["bytes"]+=((amount+unit-1)//unit)*unit
    backup=backup_directory(root,kind)
    saved=set()
    destinations=set()
    for destination,content in changes.items():
        destination=checked(destination)
        if not isinstance(content,bytes):raise ValueError("Upgrade content must be bytes")
        if destination in destinations:raise ValueError("Duplicate upgrade destination")
        destinations.add(destination)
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
        path=checked(path)
        if path not in saved:
            if path.is_symlink() or not path.is_file() or not path.resolve().is_relative_to(root):
                raise ValueError("Invalid extra backup file")
            account(backup,path.stat().st_size+4096)
            saved.add(path)
    account(backup,4096+1024*(len(changes)+len(saved)))
    report=[]
    for entry in requirements.values():
        free=disk_usage(entry["path"]).free
        needed=entry["bytes"]+reserve
        if free<needed:
            raise ValueError(f"Insufficient free disk space: need {needed} bytes, available {free} bytes at {entry['path']}")
        report.append({"path":str(entry["path"]),"required_bytes":needed,"free_bytes":free,"allocation_unit":entry["allocation_unit"]})
    return report
