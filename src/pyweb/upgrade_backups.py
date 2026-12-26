"""Manage framework upgrade snapshots without touching live application files."""
from pathlib import Path
from .upgrade_lock import serialize_apply,_ensure_ignore_rules
from tempfile import mkdtemp
from shutil import rmtree
import re

KINDS=("frontend","backend")


def _redirected(path):
    """Reject symlinks and Windows reparse points, including on Python 3.11."""
    import stat
    try:info=path.lstat()
    except FileNotFoundError:return False
    return stat.S_ISLNK(info.st_mode) or bool(getattr(info,"st_file_attributes",0)&getattr(stat,"FILE_ATTRIBUTE_REPARSE_POINT",0x400))

def backup_directory(root,kind,*,create=False):
    if kind not in KINDS:raise ValueError("Invalid backup type")
    root=Path(root).resolve(strict=True)
    directory=root
    for segment in (".mss","backups",kind):
        directory=directory/segment
        if _redirected(directory):raise ValueError("Refusing symlinked or redirected backup directory")
        if create:directory.mkdir(mode=0o700,exist_ok=True)
        if directory.exists() and not directory.is_dir():raise ValueError("Invalid backup directory")
    return directory

def create_backup(root,kind):
    directory=backup_directory(root,kind,create=True)
    # Ignore snapshots even for projects whose root gitignore predates this feature.
    _ensure_ignore_rules(directory.parent,(b"*",b"!.gitignore"))
    return Path(mkdtemp(prefix=kind+"-backup-",dir=directory))

MANIFEST=".mss-manifest.json"
CHANGESET=".mss-changes.json"

def record_upgrade_changes(backup,root,changes):
    """Record planned changes before modifying live files; covered by the manifest."""
    import json,hashlib,os
    root=Path(root).resolve(strict=True)
    backup=Path(backup)
    if _redirected(backup) or not backup.is_dir():raise ValueError("Invalid snapshot directory")
    if not any(backup.parent==backup_directory(root,kind) and re.fullmatch(kind+r"-backup-[a-zA-Z0-9_-]+",backup.name) for kind in KINDS):raise ValueError("Invalid managed snapshot location")
    if _redirected(backup/".mss-complete") or (backup/".mss-complete").exists():raise ValueError("Snapshot already completed")
    records=[]
    seen=set()
    for destination,content in sorted(changes.items(),key=lambda item:str(item[0])):
        destination=Path(destination)
        relative=destination.relative_to(root).as_posix()
        if not relative or "\\" in relative or ":" in relative or "\x00" in relative or any(part in ("",".","..") for part in relative.split("/")):raise ValueError("Invalid change path")
        if relative in seen:raise ValueError("Duplicate change path")
        seen.add(relative)
        if any(_redirected(part) for part in reversed((destination,*destination.parents)) if part!=root and part.is_relative_to(root)):raise ValueError("Symlinked change path or redirected ancestor")
        if not destination.resolve().is_relative_to(root):raise ValueError("Upgrade destination escapes project")
        if not isinstance(content,bytes):raise ValueError("Upgrade content must be bytes")
        if destination.is_symlink() or (destination.exists() and not destination.is_file()):raise ValueError("Invalid upgrade destination")
        previous=None
        if destination.exists():
            with destination.open("rb") as stream:previous=hashlib.file_digest(stream,"sha256").hexdigest()
        records.append({"path":relative,"operation":"replace" if previous is not None else "create","before_sha256":previous,"after_sha256":hashlib.sha256(content).hexdigest()})
    payload=json.dumps({"version":1,"changes":records},sort_keys=True).encode("utf-8")
    if len(payload)>16*1024*1024:raise ValueError("Change inventory exceeds size limit")
    with (backup/CHANGESET).open("xb") as stream:
        stream.write(payload)
        stream.flush()
        os.fsync(stream.fileno())
    return records

def backup_changes(root,kind,name):
    import json,hashlib
    directory=backup_directory(root,kind)
    if not isinstance(name,str) or not re.fullmatch(kind+r"-backup-[a-zA-Z0-9_-]+",name):raise ValueError("Specify a managed backup name")
    snapshot=directory/name
    if verify_snapshot(snapshot)["status"]!="verified":raise ValueError("Backup is not verified")
    inventory=snapshot/CHANGESET
    if _redirected(inventory):raise ValueError("Invalid change inventory")
    if not inventory.is_file():return []
    if inventory.stat().st_size>16*1024*1024:raise ValueError("Invalid change inventory")
    def unique_pairs(pairs):
        result={}
        for key,value in pairs:
            if key in result:raise ValueError("Duplicate inventory key")
            result[key]=value
        return result
    try:
        with inventory.open("rb") as stream:payload=stream.read(16*1024*1024+1)
        if len(payload)>16*1024*1024:raise ValueError("Change inventory exceeds size limit")
        data=json.loads(payload.decode("utf-8"),object_pairs_hook=unique_pairs)
    except (ValueError,UnicodeError,RecursionError):raise ValueError("Invalid change inventory") from None
    if not isinstance(data,dict) or set(data)!={"version","changes"} or type(data.get("version")) is not int or data.get("version")!=1 or not isinstance(data.get("changes"),list):raise ValueError("Invalid change inventory")
    root=Path(root).resolve(strict=True)
    result=[]
    seen=set()
    for row in data["changes"]:
        if not isinstance(row,dict) or set(row)!={"path","operation","before_sha256","after_sha256"}:raise ValueError("Invalid change record")
        relative=row["path"]
        if not isinstance(relative,str) or not relative or "\\" in relative or ":" in relative or "\x00" in relative or any(part in ("",".","..") for part in relative.split("/")):raise ValueError("Invalid change path")
        if relative in seen:raise ValueError("Duplicate change path")
        seen.add(relative)
        before=row["before_sha256"]
        after=row["after_sha256"]
        operation=row["operation"]
        if operation not in ("create","replace") or not isinstance(after,str) or not re.fullmatch("[0-9a-f]{64}",after):raise ValueError("Invalid change checksum")
        if operation=="create" and before is not None or operation=="replace" and (not isinstance(before,str) or not re.fullmatch("[0-9a-f]{64}",before)):raise ValueError("Invalid original checksum")
        path=root/relative
        if any(_redirected(part) for part in reversed((path,*path.parents)) if part!=root and part.is_relative_to(root)):raise ValueError("Symlinked change path or redirected ancestor")
        if not path.resolve().is_relative_to(root):raise ValueError("Invalid change path")
        if path.exists() and not path.is_file():raise ValueError("Non-regular change path")
        digest=None
        if path.is_file():
            checksum=hashlib.sha256()
            with path.open("rb") as stream:
                for chunk in iter(lambda:stream.read(1024*1024),b""):checksum.update(chunk)
            digest=checksum.hexdigest()
        state="matches-upgrade" if digest==row["after_sha256"] else "matches-original" if digest==row["before_sha256"] else "modified-or-missing"
        result.append({**row,"state":state})
    return result

def _snapshot_files(path):
    """Traverse explicitly so inaccessible directories cannot be silently omitted."""
    import stat
    path=Path(path)
    if _redirected(path) or not path.is_dir():raise ValueError("Invalid snapshot directory")
    pending=[path]
    while pending:
        directory=pending.pop()
        if _redirected(directory):raise ValueError("Symlink or reparse point in snapshot")
        for child in sorted(directory.iterdir()):
            info=child.lstat()
            if _redirected(child):raise ValueError("Symlink or reparse point in snapshot")
            if stat.S_ISDIR(info.st_mode):
                if getattr(child,"is_junction",lambda:False)():raise ValueError("Junction in snapshot")
                pending.append(child)
            elif stat.S_ISREG(info.st_mode):
                yield child,info
            else:raise ValueError("Non-regular snapshot file")


def _snapshot_inventory(path):
    import hashlib
    import stat
    import os
    records={}
    for file,info in _snapshot_files(path):
        name=file.relative_to(path).as_posix()
        if name in (MANIFEST,".mss-complete"):continue
        if not name or "\\" in name or ":" in name or "\x00" in name or any(part in ("",".","..") for part in name.split("/")):
            raise ValueError("Invalid manifest file path")
        digest=hashlib.sha256()
        size=0
        with file.open("rb") as stream:
            opened=os.fstat(stream.fileno())
            if not stat.S_ISREG(opened.st_mode) or not os.path.samestat(info,opened):raise ValueError("Snapshot file identity changed")
            for chunk in iter(lambda:stream.read(1024*1024),b""):
                digest.update(chunk)
                size+=len(chunk)
            final=os.fstat(stream.fileno())
        current=file.lstat()
        if _redirected(file) or not os.path.samestat(opened,current) or size!=opened.st_size or (opened.st_size,opened.st_mtime_ns,opened.st_ctime_ns)!=(final.st_size,final.st_mtime_ns,final.st_ctime_ns) or (final.st_size,final.st_mtime_ns,final.st_ctime_ns)!=(current.st_size,current.st_mtime_ns,current.st_ctime_ns):
            raise ValueError("Snapshot file changed during checksum")
        records[name]={"sha256":digest.hexdigest(),"size":size}
    return records

def complete_backup(path):
    import json
    path=Path(path)
    if _redirected(path) or not path.is_dir():raise ValueError("Invalid snapshot directory")
    marker=path/".mss-complete"
    if _redirected(marker) or marker.exists():raise ValueError("Snapshot already completed")
    manifest=path/MANIFEST
    if _redirected(manifest) or manifest.exists():raise ValueError("Snapshot manifest already exists")
    import os
    identity=path.lstat()
    inventory=_snapshot_inventory(path)
    if _redirected(path) or not os.path.samestat(identity,path.lstat()):raise ValueError("Snapshot directory identity changed")
    payload=json.dumps({"version":1,"files":inventory},sort_keys=True).encode("utf-8")
    if len(payload)>16*1024*1024:raise ValueError("Snapshot manifest exceeds size limit")
    with manifest.open("xb") as stream:
        stream.write(payload)
        stream.flush()
        os.fsync(stream.fileno())
    if _redirected(path) or not os.path.samestat(identity,path.lstat()):raise ValueError("Snapshot directory identity changed")
    with marker.open("xb") as stream:
        stream.write(b"1\n")
        stream.flush()
        os.fsync(stream.fileno())

def verify_snapshot(path):
    """Detect accidental corruption; manifests are checksums, not signatures."""
    import json
    path=Path(path)
    marker=path/".mss-complete"
    manifest=path/MANIFEST
    if _redirected(path) or not path.is_dir() or _redirected(marker) or not marker.is_file():
        raise ValueError("Incomplete or invalid snapshot")
    with marker.open("rb") as stream:
        if stream.read(4) not in (b"1\n",b"1\r\n"):raise ValueError("Invalid snapshot completion marker")
    if _redirected(manifest):raise ValueError("Symlinked or redirected manifest")
    if not manifest.exists():return {"status":"unverified","files":0}
    if not manifest.is_file() or manifest.stat().st_size>16*1024*1024:
        raise ValueError("Invalid snapshot manifest")
    def unique_pairs(pairs):
        result={}
        for key,value in pairs:
            if key in result:raise ValueError("Duplicate manifest key")
            result[key]=value
        return result
    try:
        with manifest.open("rb") as stream:payload=stream.read(16*1024*1024+1)
        if len(payload)>16*1024*1024:raise ValueError("Snapshot manifest exceeds size limit")
        expected=json.loads(payload.decode("utf-8"),object_pairs_hook=unique_pairs)
    except (ValueError,UnicodeError,RecursionError):
        raise ValueError("Invalid snapshot manifest") from None
    if not isinstance(expected,dict) or set(expected)!={"version","files"} or type(expected.get("version")) is not int or expected.get("version")!=1 or not isinstance(expected.get("files"),dict):
        raise ValueError("Unsupported snapshot manifest")
    for name,record in expected["files"].items():
        if not name or "\\" in name or ":" in name or "\x00" in name or any(part in ("",".","..") for part in name.split("/")) or name in (MANIFEST,".mss-complete"):
            raise ValueError("Invalid manifest file path")
        if not isinstance(record,dict) or set(record)!={"sha256","size"}:
            raise ValueError("Invalid manifest file record")
        if type(record["size"]) is not int or record["size"]<0 or not isinstance(record["sha256"],str) or not re.fullmatch("[0-9a-f]{64}",record["sha256"]):
            raise ValueError("Invalid manifest file record")
    actual=_snapshot_inventory(path)
    if expected["files"]!=actual:raise ValueError("Snapshot integrity mismatch")
    return {"status":"verified","files":len(actual)}

def verify_backup(root,kind,name):
    directory=backup_directory(root,kind)
    if not isinstance(name,str) or not re.fullmatch(kind+r"-backup-[a-zA-Z0-9_-]+",name):
        raise ValueError("Specify a managed backup name")
    return verify_snapshot(directory/name)


PIN=".mss-pinned"

def _pin_path(snapshot):
    # Keep mutable retention metadata outside the checksummed snapshot.
    return snapshot.parent/("."+snapshot.name+PIN)

def _is_pinned(snapshot):
    marker=_pin_path(snapshot)
    if _redirected(marker) or (marker.exists() and not marker.is_file()):
        raise ValueError("Invalid backup pin marker")
    if not marker.exists():return False
    with marker.open("rb") as stream:
        if stream.read(4) not in (b"1\n",b"1\r\n"):raise ValueError("Invalid backup pin marker")
    return True

@serialize_apply
def set_backup_pin(root,kind,name,*,pinned=True,apply=False):
    if type(pinned) is not bool or type(apply) is not bool:raise ValueError("Invalid pin policy")
    directory=backup_directory(root,kind)
    if not isinstance(name,str) or not re.fullmatch(kind+r"-backup-[a-zA-Z0-9_-]+",name):
        raise ValueError("Specify a managed backup name")
    snapshot=directory/name
    if _redirected(snapshot) or not snapshot.is_dir():
        raise ValueError("Backup not found")
    current=_is_pinned(snapshot)
    if apply and current!=pinned:
        marker=_pin_path(snapshot)
        if pinned:
            import os
            with marker.open("xb") as stream:
                stream.write(b"1\n")
                stream.flush()
                os.fsync(stream.fileno())
        else:
            marker.unlink()
    return {"name":name,"pinned":pinned if apply else current,"changed":current!=pinned}

def list_backups(root,kind=None,*,report_errors=False):
    if kind is not None and kind not in KINDS:raise ValueError("Invalid backup type")
    records=[]
    for category in ((kind,) if kind else KINDS):
        directory=backup_directory(root,category)
        if not directory.exists():continue
        for path in directory.iterdir():
            if not re.fullmatch(category+r"-backup-[a-zA-Z0-9_-]+",path.name):continue
            if _redirected(path):
                if report_errors:records.append({"kind":category,"path":str(path),"completed":False,"modified":path.lstat().st_mtime_ns,"pinned":True,"snapshot_error":"Redirected snapshot directory"})
                continue
            if not path.is_dir():
                if report_errors:records.append({"kind":category,"path":str(path),"completed":False,"modified":path.lstat().st_mtime_ns,"pinned":True,"snapshot_error":"Expected snapshot directory"})
                continue
            marker=path/".mss-complete"
            completed=False
            completion_error=None
            try:
                if not _redirected(marker) and marker.is_file():
                    with marker.open("rb") as stream:completed=stream.read(4) in (b"1\n",b"1\r\n")
            except (OSError,ValueError) as error:
                if not report_errors:raise
                completion_error=str(error)
            try:
                pinned=_is_pinned(path)
                pin_error=None
            except (OSError,ValueError) as error:
                if not report_errors:raise
                pinned=True
                pin_error=str(error)
            record={"kind":category,"path":str(path),"completed":completed,"modified":path.stat().st_mtime_ns,"pinned":pinned}
            if pin_error is not None:record["pin_error"]=pin_error
            if completion_error is not None:record["completion_error"]=completion_error
            records.append(record)
    return sorted(records,key=lambda row:(row["modified"],row["path"]),reverse=True)

@serialize_apply
def prune_backups(root,*,keep=3,kind=None,apply=False,protect=()):
    if type(keep) is not int or keep<1 or type(apply) is not bool:raise ValueError("Keep at least one completed backup")
    import os
    root=Path(root).resolve(strict=True)
    protected=set()
    for item in protect:
        path=Path(item)
        if not path.is_absolute():path=root/path
        path=path.resolve(strict=True)
        if not any(path.parent==backup_directory(root,category) and re.fullmatch(category+r"-backup-[a-zA-Z0-9_-]+",path.name) for category in KINDS):
            raise ValueError("Invalid protected backup path")
        protected.add(path)
    counts={category:0 for category in KINDS}
    removed=[]
    for row in list_backups(root,kind):
        if not row["completed"] or row["pinned"]:continue
        category=row["kind"]
        path=Path(row["path"])
        # Do not count unverified or damaged snapshots as usable recovery points.
        try:
            identity=path.lstat()
            if verify_snapshot(path)["status"]!="verified":continue
            if not os.path.samestat(identity,path.lstat()):continue
        except (ValueError,OSError):continue
        counts[category]+=1
        if counts[category]<=keep or path in protected:continue
        if apply:
            directory=backup_directory(root,category)
            marker=path/".mss-complete"
            if path.parent!=directory or _redirected(path) or _redirected(marker) or not marker.is_file():raise ValueError("Backup changed during pruning")
            if _is_pinned(path):raise ValueError("Backup pinned during pruning")
            if verify_snapshot(path)["status"]!="verified":raise ValueError("Backup is no longer verified")
            if not os.path.samestat(identity,path.lstat()):raise ValueError("Backup identity changed during pruning")
            if _is_pinned(path):raise ValueError("Backup pinned during pruning")
            rmtree(path)
        removed.append(str(path))
    return removed


@serialize_apply
def migrate_legacy_backups(root,*,apply=False):
    """Relocate legacy snapshots without marking them eligible for pruning."""
    if type(apply) is not bool:raise ValueError("Invalid migration mode")
    root=Path(root).resolve(strict=True)
    planned=[]
    for source in sorted(root.iterdir()):
        match=re.fullmatch(r"(frontend|backend)-backup-[a-zA-Z0-9_-]+",source.name)
        if not match or source.is_symlink() or not source.is_dir():continue
        kind=match.group(1)
        directory=backup_directory(root,kind)
        destination=directory/source.name
        if destination.exists() or destination.is_symlink():
            raise ValueError("Backup destination already exists: "+source.name)
        if (source/".mss-complete").exists() or (source/".mss-complete").is_symlink():
            raise ValueError("Legacy snapshot contains a reserved completion marker")
        planned.append((source,destination,kind))
    if apply and planned:
        import os
        import stat
        def check(source,destination,kind):
            directory=backup_directory(root,kind)
            if source.is_symlink() or not source.is_dir():raise ValueError("Legacy backup changed")
            if _redirected(source):raise ValueError("Legacy backup is a redirected directory")
            if (source/".mss-complete").exists() or (source/".mss-complete").is_symlink():
                raise ValueError("Legacy snapshot contains a reserved completion marker")
            if destination.parent!=directory or destination.exists() or destination.is_symlink():
                raise ValueError("Backup destination already exists: "+source.name)
            info=source.lstat()
            if not stat.S_ISDIR(info.st_mode) or info.st_dev!=directory.stat().st_dev:
                raise ValueError("Legacy backup requires same-filesystem migration")
            return info
        for kind in sorted({kind for _,_,kind in planned}):
            directory=backup_directory(root,kind,create=True)
            _ensure_ignore_rules(directory.parent,(b"*",b"!.gitignore"))
        identities={source:check(source,destination,kind) for source,destination,kind in planned}
        moved=[]
        try:
            for source,destination,kind in planned:
                if not os.path.samestat(identities[source],check(source,destination,kind)):
                    raise ValueError("Legacy backup identity changed")
                source.rename(destination)
                moved.append((source,destination))
        except (OSError,ValueError) as error:
            failures=[]
            for source,destination in reversed(moved):
                try:
                    if source.exists() or source.is_symlink() or destination.is_symlink() or not os.path.samestat(identities[source],destination.lstat()):
                        raise ValueError("Migration paths changed")
                    destination.rename(source)
                except (OSError,ValueError) as rollback_error:
                    failures.append(str(destination)+": "+str(rollback_error))
            if failures:
                raise ValueError("Legacy migration requires manual recovery: "+"; ".join(failures)) from error
            raise
    return [{"source":str(source),"destination":str(destination)} for source,destination,_ in planned]


@serialize_apply
def configure_editor_exclusions(root,*,apply=False):
    """Merge exclusions into ordinary VS Code JSON; never rewrite JSONC blindly."""
    import json
    import os
    import stat
    if type(apply) is not bool:raise ValueError("Invalid editor configuration mode")
    root=Path(root).resolve(strict=True)
    directory=root/".vscode"
    path=directory/"settings.json"
    def read_settings():
        if _redirected(directory) or _redirected(path):raise ValueError("Refusing redirected editor settings")
        if directory.exists() and not directory.is_dir():raise ValueError("Invalid editor settings directory")
        try:info=path.lstat()
        except FileNotFoundError:return None,None
        if not stat.S_ISREG(info.st_mode) or info.st_nlink!=1:raise ValueError("Invalid or hard-linked editor settings file")
        limit=4*1024*1024
        if info.st_size>limit:raise ValueError("Editor settings exceed size limit")
        with path.open("rb") as stream:
            if not os.path.samestat(info,os.fstat(stream.fileno())):raise ValueError("Editor settings identity changed")
            content=stream.read(limit+1)
        if len(content)>limit:raise ValueError("Editor settings exceed size limit")
        return content,info
    original,identity=read_settings()
    def unique_pairs(pairs):
        result={}
        for key,value in pairs:
            if key in result:raise ValueError("Duplicate editor settings key")
            result[key]=value
        return result
    try:data=json.loads(original.decode("utf-8") if original is not None else "{}",object_pairs_hook=unique_pairs)
    except (ValueError,UnicodeError,RecursionError):raise ValueError("Editor settings contain JSONC or invalid JSON; merge exclusions manually") from None
    if not isinstance(data,dict):raise ValueError("Expected an editor settings object")
    changed=False
    for key in ("files.watcherExclude","search.exclude","files.exclude"):
        mapping=data.setdefault(key,{})
        if not isinstance(mapping,dict):raise ValueError("Invalid editor exclusion settings: "+key)
        for pattern in ("**/.mss/backups/**","**/frontend-backup-*/**","**/backend-backup-*/**"):
            if pattern not in mapping:
                mapping[pattern]=True;changed=True
    if apply and changed:
        directory.mkdir(exist_ok=True)
        current,current_identity=read_settings()
        if current!=original or (identity is not None and (current_identity is None or not os.path.samestat(identity,current_identity))):
            raise ValueError("Editor settings changed during update")
        from .upgrade_atomic import atomic_write
        payload=(json.dumps(data,indent=2,ensure_ascii=False)+"\n").encode("utf-8")
        if len(payload)>4*1024*1024:raise ValueError("Editor settings exceed size limit")
        atomic_write(path,payload)
    return changed


@serialize_apply
def restore_backup(root,kind,name,*,apply=False,allow_conflicts=False,estimate_space=False):
    """Restore saved files only, never remove files or reverse database migrations."""
    import ast
    from shutil import copy2
    from .upgrade_atomic import atomic_write
    if any(type(value) is not bool for value in (apply,allow_conflicts,estimate_space)):raise ValueError("Invalid restore mode")
    root=Path(root).resolve(strict=True)
    directory=backup_directory(root,kind)
    if not isinstance(name,str) or not re.fullmatch(kind+r"-backup-[a-zA-Z0-9_-]+",name):
        raise ValueError("Specify a managed backup name")
    snapshot=directory/name
    marker=snapshot/".mss-complete"
    if _redirected(snapshot) or not snapshot.is_dir() or _redirected(marker) or not marker.is_file():
        raise ValueError("Only completed managed backups can be restored")
    integrity=verify_snapshot(snapshot)
    if integrity["status"]!="verified":raise ValueError("Snapshot has no integrity manifest; review older backups manually")
    if kind=="frontend":
        from .template_loader import template_files
        allowed=set(template_files("frontends","shared-ui"))-{"mss-reference-logo.b64"}
        allowed.add("mss-logo.png")
        allowed.update(("angular.json","src/app.ts","src/index.html"))
        if _redirected(root/"frontend") or _redirected(root/"frontend"/"package.json") or not (root/"frontend"/"package.json").is_file():raise ValueError("Expected generated frontend")
    else:
        allowed={"main.py"}
    def checked(path,base):
        for part in (path,*path.parents):
            if _redirected(part):raise ValueError("Refusing symlinked or redirected restore path")
            if part==base:break
        if not path.resolve().is_relative_to(base.resolve()):raise ValueError("Restore path escapes project")
        if path.exists() and not path.is_file():raise ValueError("Expected regular restore file")
    import hashlib
    changes={}
    for row in backup_changes(root,kind,snapshot.name):
        if row["path"] in changes:raise ValueError("Duplicate change path")
        changes[row["path"]]=row
    conflicts=[]
    plan=[]
    expected_saved={}
    expected_live={}
    for source,_ in _snapshot_files(snapshot):
        name=source.relative_to(snapshot).as_posix()
        if name in (".mss-complete",MANIFEST,CHANGESET):continue
        if name not in allowed:raise ValueError("Unexpected snapshot file: "+name)
        if kind=="backend":
            destination=root/name
        elif name in ("angular.json","src/app.ts","src/index.html"):
            destination=root/"frontend"/name
        else:
            destination=root/"frontend"/"public"/name
        checked(source,snapshot)
        checked(destination,root)
        # Restore is deliberately non-destructive; missing targets need manual review.
        if not destination.is_file():raise ValueError("Missing live file: "+name)
        saved=source.read_bytes()
        if kind=="backend":ast.parse(saved)
        live=destination.read_bytes()
        row=changes.get(destination.relative_to(root).as_posix())
        if row is not None:
            if row["operation"]!="replace" or hashlib.sha256(saved).hexdigest()!=row["before_sha256"]:
                raise ValueError("Snapshot does not match change inventory: "+name)
            if live!=saved and hashlib.sha256(live).hexdigest()!=row["after_sha256"]:
                conflicts.append(name)
        elif changes and live!=saved:
            conflicts.append(name)
        if saved!=live:
            plan.append((name,source,destination))
            expected_saved[name]=hashlib.sha256(saved).hexdigest()
            expected_live[name]=hashlib.sha256(live).hexdigest()
    result={"changed":[name for name,_,_ in plan],"backup":None,"integrity":integrity["status"],"conflicts":conflicts,"has_change_inventory":bool(changes)}
    if apply and conflicts and not allow_conflicts:
        raise ValueError("Restore conflicts with newer edits: "+", ".join(conflicts)+"; review preview before using --allow-conflicts")
    if not plan or not (apply or estimate_space):return result
    from .upgrade_space import check_upgrade_space
    planned={}
    for name,source,destination in plan:
        checked(source,snapshot)
        content=source.read_bytes()
        if hashlib.sha256(content).hexdigest()!=expected_saved[name]:raise ValueError("Snapshot changed during restore planning")
        planned[destination]=content
    verify_snapshot(snapshot)
    result['disk_space']=check_upgrade_space(root,kind,planned)
    if not apply:return result
    safety=create_backup(root,kind)
    result["backup"]=str(safety)
    for name,source,destination in plan:
        saved=safety/name
        saved.parent.mkdir(parents=True,exist_ok=True)
        checked(destination,root)
        if hashlib.sha256(destination.read_bytes()).hexdigest()!=expected_live[name]:raise ValueError("Live file changed during restore planning")
        copy2(destination,saved)
        if hashlib.sha256(saved.read_bytes()).hexdigest()!=expected_live[name]:raise ValueError("Safety snapshot differs from planned original")
    record_upgrade_changes(safety,root,planned)
    complete_backup(safety)
    written=[]
    try:
        for name,source,destination in plan:
            checked(source,snapshot)
            if hashlib.sha256(source.read_bytes()).hexdigest()!=expected_saved[name]:raise ValueError("Snapshot changed during restore")
            checked(destination,root)
            if hashlib.sha256(destination.read_bytes()).hexdigest()!=expected_live[name]:raise ValueError("Live file changed during restore")
            atomic_write(destination,planned[destination])
            written.append((name,destination))
    except BaseException as error:
        failures=[]
        for name,destination in reversed(written):
            try:
                checked(destination,root)
                if not destination.is_file() or destination.read_bytes()!=planned[destination]:
                    raise ValueError("Live file changed after restore write")
                saved=safety/name
                checked(saved,safety)
                original=saved.read_bytes()
                if hashlib.sha256(original).hexdigest()!=expected_live[name]:
                    raise ValueError("Safety snapshot changed during rollback")
                atomic_write(destination,original)
            except (OSError,ValueError) as rollback_error:
                failures.append(name+": "+str(rollback_error))
        if failures:
            raise ValueError("Restore rollback requires manual recovery; safety snapshot "+str(safety)+"; "+"; ".join(failures)) from error
        raise
    return result


def retention_policy(environ=None):
    """Automatic deletion is disabled unless explicitly enabled."""
    import os
    env=os.environ if environ is None else environ
    enabled=env.get("PYWEB_BACKUP_AUTO_PRUNE","false").lower()
    if enabled not in ("true","false"):
        raise ValueError("PYWEB_BACKUP_AUTO_PRUNE must be true or false")
    if enabled=="false":return None
    value=env.get("PYWEB_BACKUP_KEEP","3")
    if not re.fullmatch(r"[1-9][0-9]{0,3}",value):
        raise ValueError("PYWEB_BACKUP_KEEP must be an integer between 1 and 9999")
    return int(value)


def apply_upgrade_retention(root,kind,backup,keep):
    """Run only after upgrade success, never as part of transactional rollback."""
    if keep is None:return {}
    try:
        removed=prune_backups(root,kind=kind,keep=keep,apply=True,protect=(backup,))
        return {"pruned":removed}
    except (OSError,ValueError) as error:
        # A cleanup failure must not turn an already successful upgrade into a rollback.
        return {"retention_warning":str(error)}


def backup_report(root,kind=None,*,verify=False,inspect_incomplete=False,min_verified=0,max_age_hours=None,min_free_bytes=None,max_backup_bytes=None):
    """Read-only storage and health inventory; byte counts are logical file sizes."""
    import stat
    from shutil import disk_usage
    if type(verify) is not bool or type(inspect_incomplete) is not bool:raise ValueError("Invalid verification option")
    if type(min_verified) is not int or min_verified<0:raise ValueError("Minimum verified backups must be a non-negative integer")
    if max_age_hours is not None and (type(max_age_hours) is not int or max_age_hours<1):raise ValueError("Maximum backup age must be a positive integer")
    if min_free_bytes is not None and (type(min_free_bytes) is not int or min_free_bytes<0):raise ValueError("Minimum free bytes must be a non-negative integer")
    if max_backup_bytes is not None and (type(max_backup_bytes) is not int or max_backup_bytes<0):raise ValueError("Maximum backup bytes must be a non-negative integer")
    import time
    now=time.time_ns()
    verify=verify or min_verified>0 or max_age_hours is not None
    root=Path(root).resolve(strict=True)
    rows=[]
    for record in list_backups(root,kind,report_errors=True):
        path=Path(record["path"])
        row={**record,"name":path.name,"bytes":0,"files":0,"integrity":"not-checked","error":None}
        try:
            for file,info in _snapshot_files(path):
                row["bytes"]+=info.st_size
                row["files"]+=1
        except (OSError,ValueError) as error:
            row.update(bytes=None,files=None,integrity="error",error=str(error),size_error=str(error))
        else:
            row["size_error"]=None
        try:
            if row["size_error"] is not None:pass
            elif not record["completed"]:
                marker=path/".mss-complete"
                if _redirected(marker) or marker.exists():
                    row.update(integrity="error",error="Invalid snapshot completion marker")
                else:row["integrity"]="incomplete"
            elif verify:row["integrity"]=verify_snapshot(path)["status"]
            if row["integrity"]=="verified":
                completed_ns=(path/".mss-complete").stat().st_mtime_ns
                row["completed_ns"]=completed_ns
                row["age_hours"]=(now-completed_ns)/3_600_000_000_000
        except (OSError,ValueError) as error:
            row.update(integrity="error",error=str(error))
        if row.get("snapshot_error"):
            row.update(bytes=None,files=None,integrity="error",error=row["snapshot_error"],size_error=row["snapshot_error"])
        if row.get("completion_error"):
            row.update(integrity="error",error=row["completion_error"])
        if row.get("pin_error"):
            row.update(integrity="error",error=row["pin_error"])
        if inspect_incomplete and not row["completed"]:
            try:row["recovery"]=inspect_interrupted_upgrade(root,row["kind"],row["name"])
            except (OSError,ValueError) as error:row["recovery"]={"status":"error","trusted":False,"error":str(error)}
        rows.append(row)
    summaries={}
    for category in ((kind,) if kind else KINDS):
        subset=[row for row in rows if row["kind"]==category]
        summaries[category]={"count":len(subset),"pinned":sum(row["pinned"] for row in subset),"incomplete":sum(not row["completed"] for row in subset),"known_bytes":sum(row["bytes"] or 0 for row in subset),"errors":sum(row["error"] is not None for row in subset)}
    for category,summary in summaries.items():
        summary["verified"]=sum(row["integrity"]=="verified" for row in rows if row["kind"]==category) if verify else None
        summary["minimum_verified"]=min_verified
        summary["unknown_sizes"]=sum(row["bytes"] is None for row in rows if row["kind"]==category)
    if inspect_incomplete:
        for category,summary in summaries.items():
            recoveries=[row["recovery"] for row in rows if row["kind"]==category and "recovery" in row]
            summary["recovery"]={"inspected":len(recoveries),"errors":sum(item["status"]=="error" for item in recoveries),"without_inventory":sum(item["status"]=="no-inventory" for item in recoveries),"files":sum(item.get("summary",{}).get("total",0) for item in recoveries),"missing_or_invalid_original_copies":sum(item.get("summary",{}).get("missing_or_invalid_original_copies",0) for item in recoveries)}
    disk=disk_usage(root)
    issues=[{"kind":row["kind"],"name":row["name"],"reason":row["integrity"]} for row in rows if row["integrity"] in ("error","incomplete","unverified")]
    if min_verified:
        for category,summary in summaries.items():
            if summary["verified"]<min_verified:
                issues.append({"kind":category,"name":None,"reason":"insufficient-verified-backups","required":min_verified,"actual":summary["verified"]})
    if max_age_hours is not None:
        for row in rows:
            if row["integrity"]=="verified" and row.get("age_hours",0)<0:
                issues.append({"kind":row["kind"],"name":row["name"],"reason":"future-completion-timestamp","age_hours":row["age_hours"]})
        for category,summary in summaries.items():
            ages=[row["age_hours"] for row in rows if row["kind"]==category and row["integrity"]=="verified" and 0<=row.get("age_hours",-1)]
            newest=min(ages,default=None)
            summary["newest_verified_age_hours"]=newest
            summary["maximum_age_hours"]=max_age_hours
            if newest is None or newest>max_age_hours:
                issues.append({"kind":category,"name":None,"reason":"no-fresh-verified-backup","maximum_age_hours":max_age_hours,"newest_age_hours":newest})
    storage=[]
    if min_free_bytes is not None:
        for category in summaries:
            directory=backup_directory(root,category)
            while not directory.exists():directory=directory.parent
            try:capacity=disk_usage(directory)
            except OSError as error:
                storage.append({"kind":category,"path":str(directory),"free_bytes":None,"minimum_free_bytes":min_free_bytes,"error":str(error)})
                issues.append({"kind":category,"name":None,"reason":"storage-capacity-unavailable","error":str(error)})
                continue
            storage.append({"kind":category,"path":str(directory),"free_bytes":capacity.free,"minimum_free_bytes":min_free_bytes})
            if capacity.free<min_free_bytes:
                issues.append({"kind":category,"name":None,"reason":"insufficient-free-space","required":min_free_bytes,"actual":capacity.free})
    budget=None
    if max_backup_bytes is not None:
        known=sum(row["bytes"] or 0 for row in rows)
        unknown=sum(row["bytes"] is None for row in rows)
        budget={"maximum_bytes":max_backup_bytes,"known_bytes":known,"unknown_snapshots":unknown,"passed":known<=max_backup_bytes and unknown==0}
        if known>max_backup_bytes:
            issues.append({"kind":kind,"name":None,"reason":"backup-budget-exceeded","maximum":max_backup_bytes,"actual":known})
        if unknown:
            issues.append({"kind":kind,"name":None,"reason":"backup-budget-unknown","unknown_snapshots":unknown})
    return {"backup_budget":budget,"storage_checks":storage,"minimum_free_bytes":min_free_bytes,"maximum_age_hours":max_age_hours,"minimum_verified":min_verified,"healthy":not issues if verify else None,"storage_policy_passed":not any(issue["reason"] in ("insufficient-free-space","storage-capacity-unavailable") for issue in issues) if min_free_bytes is not None else None,"issues":issues,"backups":rows,"summary":summaries,"known_bytes":sum(row["bytes"] or 0 for row in rows),"disk_free_bytes":disk.free,"disk_total_bytes":disk.total}


def inspect_interrupted_upgrade(root,kind,name):
    """Inspect an incomplete snapshot without trusting it or changing project files."""
    import json
    import hashlib
    import stat
    root=Path(root).resolve(strict=True)
    directory=backup_directory(root,kind)
    if not isinstance(name,str) or not re.fullmatch(kind+r"-backup-[a-zA-Z0-9_-]+",name):
        raise ValueError("Specify a managed backup name")
    snapshot=directory/name
    if _redirected(snapshot) or not snapshot.is_dir():
        raise ValueError("Backup not found")
    marker=snapshot/".mss-complete"
    if _redirected(marker) or marker.exists():
        raise ValueError("Use backup:verify for completed snapshots")
    inventory=snapshot/CHANGESET
    result={"name":name,"trusted":False,"status":"no-inventory","changes":[]}
    if _redirected(inventory):raise ValueError("Symlinked change inventory")
    if not inventory.exists():return result
    if not inventory.is_file() or inventory.stat().st_size>16*1024*1024:
        raise ValueError("Invalid change inventory")
    def unique_pairs(pairs):
        result={}
        for key,value in pairs:
            if key in result:raise ValueError("Duplicate inventory key")
            result[key]=value
        return result
    try:
        with inventory.open("rb") as stream:payload=stream.read(16*1024*1024+1)
        if len(payload)>16*1024*1024:raise ValueError("Change inventory exceeds size limit")
        data=json.loads(payload.decode("utf-8"),object_pairs_hook=unique_pairs)
    except (ValueError,UnicodeError,RecursionError):
        raise ValueError("Invalid change inventory") from None
    if not isinstance(data,dict) or set(data)!={"version","changes"} or type(data.get("version")) is not int or data.get("version")!=1 or not isinstance(data.get("changes"),list):
        raise ValueError("Invalid change inventory")
    seen=set()
    for row in data["changes"]:
        if not isinstance(row,dict) or set(row)!={"path","operation","before_sha256","after_sha256"}:raise ValueError("Invalid change record")
        relative=row.get("path")
        before=row.get("before_sha256")
        after=row.get("after_sha256")
        operation=row.get("operation")
        if not isinstance(relative,str) or not relative or "\\" in relative or ":" in relative or "\x00" in relative:
            raise ValueError("Invalid change path")
        parts=relative.split("/")
        if any(part in ("",".","..") for part in parts) or relative in seen:
            raise ValueError("Invalid or duplicate change path")
        seen.add(relative)
        if operation not in ("create","replace") or not isinstance(after,str) or not re.fullmatch("[0-9a-f]{64}",after):
            raise ValueError("Invalid change checksum")
        if operation=="create" and before is not None or operation=="replace" and (not isinstance(before,str) or not re.fullmatch("[0-9a-f]{64}",before)):
            raise ValueError("Invalid original checksum")
        if kind=="backend":
            if relative!="main.py" and relative not in ("database/migrations/0014a_team_schema.py","database/migrations/0017_profile_photos.py"):
                raise ValueError("Unmanaged backend change path")
            saved=snapshot/relative
        else:
            if relative in ("frontend/angular.json","frontend/src/app.ts","frontend/src/index.html"):
                saved=snapshot/relative.removeprefix("frontend/")
            elif relative.startswith("frontend/public/"):
                from .template_loader import template_files
                allowed=set(template_files("frontends","shared-ui"))-{"mss-reference-logo.b64"}
                allowed.add("mss-logo.png")
                asset=relative.removeprefix("frontend/public/")
                if asset not in allowed:raise ValueError("Unmanaged frontend asset")
                saved=snapshot/asset
            else:raise ValueError("Unmanaged frontend change path")
        def digest(path,base):
            for part in (path,*path.parents):
                if _redirected(part):raise ValueError("Symlinked or redirected recovery path")
                if part==base:break
            if not path.resolve().is_relative_to(base):raise ValueError("Recovery path escapes project")
            if not path.exists():return None
            if not stat.S_ISREG(path.stat().st_mode):raise ValueError("Non-regular recovery file")
            checksum=hashlib.sha256()
            with path.open("rb") as stream:
                for chunk in iter(lambda:stream.read(1024*1024),b""):checksum.update(chunk)
            return checksum.hexdigest()
        live=digest(root/relative,root)
        archived=digest(saved,snapshot) if operation=="replace" else None
        state="missing" if live is None else "matches-original" if live==before else "matches-upgrade" if live==after else "modified"
        result["changes"].append({"path":relative,"operation":operation,"state":state,"original_copy_matches":archived==before if operation=="replace" else None})
    result["status"]="review-required"
    counts={state:0 for state in ("matches-original","matches-upgrade","missing","modified")}
    for change in result["changes"]:counts[change["state"]]+=1
    result["summary"]={"total":len(result["changes"]),"states":counts,"missing_or_invalid_original_copies":sum(change["original_copy_matches"] is False for change in result["changes"])}
    return result
