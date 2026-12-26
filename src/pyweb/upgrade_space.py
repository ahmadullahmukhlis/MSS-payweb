"""Conservative disk-space preflight for managed upgrade operations."""
import os
import re
from pathlib import Path
from shutil import disk_usage

def _windows_allocation_unit(path):
    """Query the actual volume containing an existing directory."""
    import ctypes
    from ctypes import wintypes
    kernel=ctypes.WinDLL("kernel32",use_last_error=True)
    volume=ctypes.create_unicode_buffer(32768)
    volume_path=kernel.GetVolumePathNameW
    volume_path.argtypes=[wintypes.LPCWSTR,wintypes.LPWSTR,wintypes.DWORD]
    volume_path.restype=wintypes.BOOL
    if not volume_path(str(path),volume,len(volume)):
        raise ctypes.WinError(ctypes.get_last_error())
    disk_free=kernel.GetDiskFreeSpaceW
    disk_free.argtypes=[wintypes.LPCWSTR]+[ctypes.POINTER(wintypes.DWORD)]*4
    disk_free.restype=wintypes.BOOL
    sectors,sector_bytes,free,total=(wintypes.DWORD() for _ in range(4))
    if not disk_free(volume.value,ctypes.byref(sectors),ctypes.byref(sector_bytes),ctypes.byref(free),ctypes.byref(total)):
        raise ctypes.WinError(ctypes.get_last_error())
    unit=sectors.value*sector_bytes.value
    if unit<=0:raise OSError("Invalid Windows allocation unit")
    return max(4096,unit)


def _allocation_unit(path):
    """Use the filesystem fragment size where available, with a portable fallback."""
    if os.name=="nt":return _windows_allocation_unit(path)
    statvfs=getattr(os,"statvfs",None)
    if statvfs is None:return 4096
    info=statvfs(path)
    unit=info.f_frsize or info.f_bsize
    if type(unit) is not int or unit<=0:raise ValueError("Invalid filesystem allocation unit")
    return max(4096,unit)


class InsufficientUpgradeSpace(ValueError):
    """Structured capacity failure, compatible with existing ValueError handlers."""

    def __init__(self,path,required_bytes,free_bytes,breakdown):
        self.path=str(path)
        self.required_bytes=required_bytes
        self.free_bytes=free_bytes
        self.shortfall_bytes=required_bytes-free_bytes
        self.breakdown=dict(breakdown)
        details=", ".join(f"{key}={value}" for key,value in self.breakdown.items())
        super().__init__(f"Insufficient free disk space: need {required_bytes} bytes, available {free_bytes} bytes at {self.path}; shortfall={self.shortfall_bytes} bytes; {details}")


def _storage_device(path):
    return path.stat().st_dev


def check_upgrade_space(root,kind,changes,*,extra_backups=()):
    from .upgrade_backups import backup_directory,_redirected
    root=Path(root).resolve(strict=True)
    reserve=os.getenv("PYWEB_BACKUP_FREE_RESERVE_BYTES","16777216")
    if not re.fullmatch(r"[0-9]{1,12}",reserve):
        raise ValueError("PYWEB_BACKUP_FREE_RESERVE_BYTES must be a non-negative integer")
    reserve=int(reserve)
    requirements={}
    missing_directories=set()
    storage_devices={}
    storage_identities={}
    def checked(path):
        path=Path(path)
        if not path.is_absolute():path=root/path
        if not path.is_relative_to(root) or ".." in path.relative_to(root).parts:
            raise ValueError("Upgrade destination escapes project")
        for part in reversed((path,*path.parents)):
            if part==root or not part.is_relative_to(root):continue
            if _redirected(part):raise ValueError("Refusing symlinked or redirected upgrade storage")
            if part!=path and part.exists() and not part.is_dir():raise ValueError("Invalid upgrade storage directory")
        if not path.resolve().is_relative_to(root):raise ValueError("Upgrade destination escapes project")
        return path
    def account(path,amount,category,*,file_overhead=False):
        existing=checked(path)
        pending=[]
        while not existing.exists():
            if _redirected(existing):raise ValueError("Refusing symlinked upgrade storage")
            pending.append(existing)
            existing=existing.parent
        if not existing.is_dir():raise ValueError("Invalid upgrade storage directory")
        device=_storage_device(existing)
        if existing in storage_devices and storage_devices[existing]!=device:
            raise ValueError("Upgrade storage filesystem changed during estimation")
        storage_devices[existing]=device
        info=existing.lstat()
        identity=(info.st_dev,info.st_ino)
        if existing in storage_identities and storage_identities[existing]!=identity:
            raise ValueError("Upgrade storage directory identity changed")
        storage_identities[existing]=identity
        if device not in requirements:
            unit=_allocation_unit(existing)
            if type(unit) is not int or unit<=0:raise ValueError("Invalid filesystem allocation unit")
            requirements[device]={"path":existing,"bytes":0,"allocation_unit":unit,"breakdown":{"backup_bytes":0,"replacement_bytes":0,"metadata_bytes":0}}
        entry=requirements[device]
        unit=entry["allocation_unit"]
        rounded=((amount+unit-1)//unit)*unit
        if file_overhead:rounded+=unit
        entry["bytes"]+=rounded
        entry["breakdown"][category]+=rounded
        for directory in pending:
            if directory not in missing_directories:
                missing_directories.add(directory)
                entry["bytes"]+=unit
                entry["breakdown"]["metadata_bytes"]+=unit
    backup=backup_directory(root,kind)
    saved=set()
    destinations=set()
    original_identity={}
    def fingerprint(info):
        return (info.st_dev,info.st_ino,info.st_size,info.st_mtime_ns,info.st_ctime_ns,info.st_nlink,info.st_mode)
    for destination,content in changes.items():
        destination=checked(destination)
        if destination==root or destination.is_relative_to(root/".mss"):
            raise ValueError("Upgrade destination overlaps reserved project storage")
        if not isinstance(content,bytes):raise ValueError("Upgrade content must be bytes")
        if destination in destinations:raise ValueError("Duplicate upgrade destination")
        if any(parent in destinations for parent in destination.parents) or any(destination in other.parents for other in destinations):
            raise ValueError("Conflicting upgrade destination paths")
        destinations.add(destination)
        if not destination.resolve().is_relative_to(root):
            raise ValueError("Upgrade destination escapes project")
        if destination.is_symlink():raise ValueError("Refusing symlinked upgrade destination")
        if destination.exists():
            if not destination.is_file():raise ValueError("Invalid upgrade destination")
            info=destination.stat()
            if info.st_nlink!=1:raise ValueError("Refusing hardlinked upgrade destination")
            original_identity[destination]=fingerprint(info)
            saved.add(destination)
            account(backup,info.st_size,"backup_bytes",file_overhead=True)
        else:original_identity[destination]=None
        # Allow for a full replacement even when the existing file is smaller.
        account(destination.parent,len(content),"replacement_bytes",file_overhead=True)
    for path in extra_backups:
        path=checked(path)
        if path==root or path.is_relative_to(root/".mss"):
            raise ValueError("Extra backup overlaps reserved project storage")
        if path not in saved:
            if path.is_symlink() or not path.is_file() or not path.resolve().is_relative_to(root):
                raise ValueError("Invalid extra backup file")
            info=path.stat()
            original_identity[path]=fingerprint(info)
            account(backup,info.st_size,"backup_bytes",file_overhead=True)
            saved.add(path)
    if not destinations and not saved:return []
    # Reserve separate allocations for the snapshot directory, completion marker,
    # manifest and change inventory; metadata files cannot share allocation units.
    account(backup,4096,"metadata_bytes")
    account(backup,2,"metadata_bytes")
    # Backup creation may also create or extend its shared ignore file.
    ignore=checked(backup.parent/".gitignore")
    if ignore.exists():
        if not ignore.is_file() or ignore.stat().st_nlink!=1:raise ValueError("Invalid backup ignore file")
        if ignore.stat().st_size>1024*1024:raise ValueError("Backup ignore file exceeds size limit")
    account(backup.parent,4096,"metadata_bytes")
    import json
    def path_bytes(path):
        return len(json.dumps(path.relative_to(root).as_posix(),ensure_ascii=True).encode("ascii"))
    manifest_estimate=1024+sum(512+path_bytes(path) for path in saved)
    inventory_estimate=1024+sum(512+path_bytes(path) for path in destinations)
    # Conservative limit: avoid starting upgrades whose estimated metadata exceeds the writer limit.
    if max(manifest_estimate,inventory_estimate)>16*1024*1024:
        raise ValueError("Estimated upgrade metadata exceeds size limit")
    account(backup,manifest_estimate,"metadata_bytes")
    account(backup,inventory_estimate,"metadata_bytes")
    report=[]
    for entry in requirements.values():
        free=disk_usage(entry["path"]).free
        if type(free) is not int or free<0:raise ValueError("Invalid filesystem available capacity")
        needed=entry["bytes"]+reserve
        if free<needed:
            raise InsufficientUpgradeSpace(entry["path"],needed,free,{**entry["breakdown"],"reserve_bytes":reserve})
        report.append({"path":str(entry["path"]),"required_bytes":needed,"free_bytes":free,"allocation_unit":entry["allocation_unit"],"breakdown":{**entry["breakdown"],"reserve_bytes":reserve},"headroom_bytes":free-needed})
    for directory in missing_directories:
        checked(directory)
        if directory.exists():raise ValueError("Upgrade storage directory appeared during estimation")
    for directory,device in storage_devices.items():
        checked(directory)
        info=directory.lstat()
        if (info.st_dev,info.st_ino)!=storage_identities[directory]:raise ValueError("Upgrade storage directory identity changed")
        if not directory.is_dir() or _storage_device(directory)!=device:
            raise ValueError("Upgrade storage filesystem changed during estimation")
    for destination,expected in original_identity.items():
        checked(destination)
        try:current=fingerprint(destination.lstat())
        except FileNotFoundError:current=None
        if current!=expected:raise ValueError("Upgrade destination changed during capacity estimation")
    return report
