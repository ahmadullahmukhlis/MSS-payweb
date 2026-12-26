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
    if apply:
        for source,destination,kind in planned:
            directory=backup_directory(root,kind,create=True)
            ignore=directory.parent/".gitignore"
            if ignore.is_symlink():raise ValueError("Refusing symlinked backup ignore file")
            if not ignore.exists():
                try:
                    with ignore.open("x",encoding="utf-8") as stream:stream.write("*\\n!.gitignore\\n".replace("\\n","\n"))
                except FileExistsError:pass
            if source.is_symlink() or not source.is_dir():raise ValueError("Legacy backup changed")
            # Reserve the destination exclusively; do not overwrite any snapshot.
            destination.mkdir(mode=0o700)
            try:
                source.rename(destination)
            except BaseException:
                destination.rmdir()
                raise
    return [{"source":str(source),"destination":str(destination)} for source,destination,_ in planned]


def configure_editor_exclusions(root,*,apply=False):
    """Merge exclusions into ordinary VS Code JSON; never rewrite JSONC blindly."""
    import json
    if type(apply) is not bool:raise ValueError("Invalid editor configuration mode")
    root=Path(root).resolve(strict=True)
    directory=root/".vscode"
    path=directory/"settings.json"
    if directory.is_symlink() or path.is_symlink():raise ValueError("Refusing symlinked editor settings")
    if directory.exists() and not directory.is_dir():raise ValueError("Invalid editor settings directory")
    original=path.read_text(encoding="utf-8") if path.exists() else "{}"
    try:data=json.loads(original)
    except ValueError:raise ValueError("Editor settings contain JSONC or invalid JSON; merge exclusions manually") from None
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
        from tempfile import NamedTemporaryFile
        temp=None
        try:
            with NamedTemporaryFile(mode="w",encoding="utf-8",dir=directory,delete=False) as stream:
                temp=Path(stream.name)
                stream.write(json.dumps(data,indent=2,ensure_ascii=False)+"\n")
            if path.is_symlink() or (path.read_text(encoding="utf-8") if path.exists() else "{}")!=original:
                raise ValueError("Editor settings changed during update")
            temp.replace(path)
        finally:
            if temp is not None:temp.unlink(missing_ok=True)
    return changed
