from collections import namedtuple
import pytest
from pyweb.upgrade_space import check_upgrade_space

Usage=namedtuple("Usage","total used free")

def test_insufficient_storage_is_non_destructive(tmp_path,monkeypatch):
    live=tmp_path/"main.py"
    live.write_bytes(b"original")
    monkeypatch.setattr("pyweb.upgrade_space.disk_usage",lambda path:Usage(100,99,1))
    monkeypatch.setenv("PYWEB_BACKUP_FREE_RESERVE_BYTES","0")
    with pytest.raises(ValueError,match="Insufficient free disk space"):
        check_upgrade_space(tmp_path,"backend",{live:b"new"})
    assert live.read_bytes()==b"original"
    assert not (tmp_path/".mss").exists()

def test_sufficient_storage_and_reserve_validation(tmp_path,monkeypatch):
    monkeypatch.setattr("pyweb.upgrade_space.disk_usage",lambda path:Usage(10**9,0,10**9))
    monkeypatch.setenv("PYWEB_BACKUP_FREE_RESERVE_BYTES","1024")
    live=tmp_path/"main.py"
    report=check_upgrade_space(tmp_path,"backend",{live:b"new"})
    assert report and report[0]["required_bytes"]>1024
    monkeypatch.setenv("PYWEB_BACKUP_FREE_RESERVE_BYTES","-1")
    with pytest.raises(ValueError,match="non-negative"):
        check_upgrade_space(tmp_path,"backend",{live:b"new"})


def test_duplicate_extra_backups_counted_once(tmp_path,monkeypatch):
    monkeypatch.setattr("pyweb.upgrade_space.disk_usage",lambda path:Usage(10**9,0,10**9))
    live=tmp_path/"main.py"
    live.write_bytes(b"original")
    first=check_upgrade_space(tmp_path,"backend",{},extra_backups=[live])
    second=check_upgrade_space(tmp_path,"backend",{},extra_backups=[live,live])
    assert first==second

def test_duplicate_destination_alias_rejected(tmp_path):
    live=tmp_path/"main.py"
    with pytest.raises(ValueError,match="Duplicate upgrade destination"):
        check_upgrade_space(tmp_path,"backend",{live:b"a",str(live):b"b"})

def test_preflight_rejects_redirected_ancestor(tmp_path):
    actual=tmp_path/"actual"
    actual.mkdir()
    alias=tmp_path/"alias"
    try:alias.symlink_to(actual,target_is_directory=True)
    except (OSError,NotImplementedError):pytest.skip("Symlinks unavailable")
    with pytest.raises(ValueError,match="redirected upgrade storage"):
        check_upgrade_space(tmp_path,"backend",{alias/"nested"/"main.py":b"new"})
    assert not (tmp_path/".mss").exists()

def test_preflight_rejects_non_bytes(tmp_path):
    with pytest.raises(ValueError,match="must be bytes"):
        check_upgrade_space(tmp_path,"backend",{tmp_path/"main.py":"new"})


def test_allocation_unit_rounding(tmp_path,monkeypatch):
    monkeypatch.setenv("PYWEB_BACKUP_FREE_RESERVE_BYTES","0")
    monkeypatch.setattr("pyweb.upgrade_space._allocation_unit",lambda path:65536)
    monkeypatch.setattr("pyweb.upgrade_space.disk_usage",lambda path:Usage(10**9,0,10**9))
    live=tmp_path/"main.py"
    live.write_bytes(b"original")
    report=check_upgrade_space(tmp_path,"backend",{live:b"new"})
    assert report[0]["allocation_unit"]==65536
    assert report[0]["required_bytes"]==12*65536

def test_allocation_rounding_rejects_insufficient_capacity(tmp_path,monkeypatch):
    monkeypatch.setenv("PYWEB_BACKUP_FREE_RESERVE_BYTES","0")
    monkeypatch.setattr("pyweb.upgrade_space._allocation_unit",lambda path:65536)
    monkeypatch.setattr("pyweb.upgrade_space.disk_usage",lambda path:Usage(10**9,0,100000))
    with pytest.raises(ValueError,match="Insufficient free disk space"):
        check_upgrade_space(tmp_path,"backend",{tmp_path/"main.py":b"new"})
    assert not (tmp_path/".mss").exists()

def test_allocation_unit_portable_fallback(tmp_path,monkeypatch):
    import os
    from pyweb.upgrade_space import _allocation_unit
    if os.name=="nt":pytest.skip("Windows uses native allocation discovery")
    monkeypatch.delattr(os,"statvfs",raising=False)
    assert _allocation_unit(tmp_path)==4096


def test_native_windows_allocation(tmp_path):
    import os
    from pyweb.upgrade_space import _windows_allocation_unit
    if os.name!="nt":pytest.skip("Requires native Windows volume API")
    unit=_windows_allocation_unit(tmp_path)
    assert isinstance(unit,int) and unit>=4096
    assert unit&(unit-1)==0

def test_allocation_discovery_cached_per_device(tmp_path,monkeypatch):
    calls=[]
    def allocation(path):
        calls.append(path)
        return 4096
    monkeypatch.setattr("pyweb.upgrade_space._allocation_unit",allocation)
    monkeypatch.setattr("pyweb.upgrade_space.disk_usage",lambda path:Usage(10**9,0,10**9))
    live=tmp_path/"main.py"
    live.write_bytes(b"old")
    report=check_upgrade_space(tmp_path,"backend",{live:b"new"})
    assert len(calls)==len(report)==1


def test_preflight_breakdown_matches_total(tmp_path,monkeypatch):
    monkeypatch.setenv("PYWEB_BACKUP_FREE_RESERVE_BYTES","1024")
    monkeypatch.setattr("pyweb.upgrade_space._allocation_unit",lambda path:4096)
    monkeypatch.setattr("pyweb.upgrade_space.disk_usage",lambda path:Usage(100000,0,100000))
    live=tmp_path/"main.py"
    live.write_bytes(b"old")
    row=check_upgrade_space(tmp_path,"backend",{live:b"new"})[0]
    assert row["breakdown"]=={"backup_bytes":8192,"replacement_bytes":8192,"metadata_bytes":32768,"reserve_bytes":1024}
    assert row["required_bytes"]==sum(row["breakdown"].values())
    assert row["headroom_bytes"]==100000-row["required_bytes"]

def test_preflight_breakdown_for_created_file(tmp_path,monkeypatch):
    monkeypatch.setenv("PYWEB_BACKUP_FREE_RESERVE_BYTES","0")
    monkeypatch.setattr("pyweb.upgrade_space._allocation_unit",lambda path:4096)
    monkeypatch.setattr("pyweb.upgrade_space.disk_usage",lambda path:Usage(100000,0,100000))
    row=check_upgrade_space(tmp_path,"backend",{tmp_path/"main.py":b"new"})[0]
    assert row["breakdown"]["backup_bytes"]==0
    assert row["breakdown"]["replacement_bytes"]==8192
    assert row["required_bytes"]==sum(row["breakdown"].values())

def test_preflight_error_includes_shortfall(tmp_path,monkeypatch):
    monkeypatch.setenv("PYWEB_BACKUP_FREE_RESERVE_BYTES","0")
    monkeypatch.setattr("pyweb.upgrade_space._allocation_unit",lambda path:4096)
    monkeypatch.setattr("pyweb.upgrade_space.disk_usage",lambda path:Usage(100000,99000,1000))
    with pytest.raises(ValueError,match="shortfall=39960 bytes") as error:
        check_upgrade_space(tmp_path,"backend",{tmp_path/"main.py":b"new"})
    assert "backup_bytes=0" in str(error.value)
    assert "replacement_bytes=8192" in str(error.value)
    assert "metadata_bytes=32768" in str(error.value)
    assert not (tmp_path/".mss").exists()


def test_large_cluster_overhead_is_separate(tmp_path,monkeypatch):
    monkeypatch.setenv("PYWEB_BACKUP_FREE_RESERVE_BYTES","0")
    monkeypatch.setattr("pyweb.upgrade_space._allocation_unit",lambda path:65536)
    monkeypatch.setattr("pyweb.upgrade_space.disk_usage",lambda path:Usage(10**9,0,10**9))
    row=check_upgrade_space(tmp_path,"backend",{tmp_path/"main.py":b"x"})[0]
    assert row["breakdown"]["replacement_bytes"]==2*65536
    assert row["required_bytes"]==10*65536


def test_preflight_checks_redirected_parent_before_resolving_child(tmp_path,monkeypatch):
    from pathlib import Path
    from pyweb import upgrade_backups
    parent=tmp_path/"frontend"
    parent.mkdir()
    target=parent/"main.py"
    redirected=upgrade_backups._redirected
    monkeypatch.setattr(upgrade_backups,"_redirected",lambda path:path==parent or redirected(path))
    resolve=Path.resolve
    def guarded(path,*args,**kwargs):
        if path==target:raise AssertionError("Redirected child must not be resolved")
        return resolve(path,*args,**kwargs)
    monkeypatch.setattr(Path,"resolve",guarded)
    with pytest.raises(ValueError,match="redirected upgrade storage"):
        check_upgrade_space(tmp_path,"frontend",{target:b"new"})
    assert not target.exists()


def test_preflight_rejects_file_as_destination_ancestor(tmp_path):
    parent=tmp_path/"frontend"
    parent.write_bytes(b"existing file")
    with pytest.raises(ValueError,match="Invalid upgrade storage directory"):
        check_upgrade_space(tmp_path,"frontend",{parent/"nested"/"asset.js":b"new"})
    assert parent.read_bytes()==b"existing file"
    assert not (tmp_path/".mss").exists()


@pytest.mark.parametrize("reverse",[False,True])
def test_preflight_rejects_conflicting_planned_paths(tmp_path,reverse):
    parent=tmp_path/"frontend"
    changes=[(parent,b"file"),(parent/"asset.js",b"asset")]
    if reverse:changes.reverse()
    with pytest.raises(ValueError,match="Conflicting upgrade destination paths"):
        check_upgrade_space(tmp_path,"frontend",dict(changes))
    assert not parent.exists()
    assert not (tmp_path/".mss").exists()


@pytest.mark.parametrize("relative",[".mss",".mss/upgrade.lock",".mss/backups/backend/file"])
def test_preflight_rejects_reserved_destinations(tmp_path,relative):
    with pytest.raises(ValueError,match="reserved project storage"):
        check_upgrade_space(tmp_path,"backend",{relative:b"new"})
    assert not (tmp_path/".mss").exists()

def test_preflight_rejects_reserved_extra_backup(tmp_path):
    with pytest.raises(ValueError,match="reserved project storage"):
        check_upgrade_space(tmp_path,"backend",{},extra_backups=[".mss/upgrade.lock"])


def test_missing_destination_directories_counted_once(tmp_path,monkeypatch):
    monkeypatch.setenv("PYWEB_BACKUP_FREE_RESERVE_BYTES","0")
    monkeypatch.setattr("pyweb.upgrade_space._allocation_unit",lambda path:4096)
    monkeypatch.setattr("pyweb.upgrade_space.disk_usage",lambda path:Usage(10**9,0,10**9))
    row=check_upgrade_space(tmp_path,"backend",{"nested/sub/a":b"a","nested/sub/b":b"b"})[0]
    assert row["breakdown"]["metadata_bytes"]==10*4096
    assert row["breakdown"]["replacement_bytes"]==4*4096
    assert not (tmp_path/"nested").exists()


def test_snapshot_metadata_files_have_separate_allocations(tmp_path,monkeypatch):
    monkeypatch.setenv("PYWEB_BACKUP_FREE_RESERVE_BYTES","0")
    monkeypatch.setattr("pyweb.upgrade_space._allocation_unit",lambda path:65536)
    monkeypatch.setattr("pyweb.upgrade_space.disk_usage",lambda path:Usage(10**9,0,10**9))
    row=check_upgrade_space(tmp_path,"backend",{"main.py":b"x"})[0]
    assert row["breakdown"]=={
        "metadata_bytes":8*65536,"replacement_bytes":2*65536,
        "backup_bytes":0,"reserve_bytes":0}
    assert row["required_bytes"]==10*65536
    # A replacement reserves both its rounded payload and file overhead.
    # Metadata capacity must not absorb either allocation.
    monkeypatch.setattr("pyweb.upgrade_space.disk_usage",lambda path:Usage(10**9,0,9*65536))
    with pytest.raises(ValueError,match="shortfall=65536 bytes"):
        check_upgrade_space(tmp_path,"backend",{"main.py":b"x"})
    monkeypatch.setattr("pyweb.upgrade_space.disk_usage",lambda path:Usage(10**9,0,10*65536))
    assert check_upgrade_space(tmp_path,"backend",{"main.py":b"x"})[0]["headroom_bytes"]==0
    assert not (tmp_path/".mss").exists()
    assert not (tmp_path/"main.py").exists()


def test_metadata_estimate_accounts_for_long_encoded_paths(tmp_path,monkeypatch):
    monkeypatch.setenv("PYWEB_BACKUP_FREE_RESERVE_BYTES","0")
    monkeypatch.setattr("pyweb.upgrade_space._allocation_unit",lambda path:4096)
    monkeypatch.setattr("pyweb.upgrade_space.disk_usage",lambda path:Usage(10**9,0,10**9))
    short={f"file{i}.py":b"x" for i in range(5)}
    long={("é"*120)+f"{i}.py":b"x" for i in range(5)}
    a=check_upgrade_space(tmp_path,"backend",short)[0]
    b=check_upgrade_space(tmp_path,"backend",long)[0]
    assert b["breakdown"]["metadata_bytes"]>a["breakdown"]["metadata_bytes"]


@pytest.mark.parametrize("unit",[0,-1,True,None])
def test_preflight_rejects_invalid_allocation_unit(tmp_path,monkeypatch,unit):
    monkeypatch.setattr("pyweb.upgrade_space._allocation_unit",lambda path:unit)
    with pytest.raises(ValueError,match="Invalid filesystem allocation unit"):
        check_upgrade_space(tmp_path,"backend",{"main.py":b"new"})
    assert not (tmp_path/".mss").exists()

@pytest.mark.parametrize("free",[-1,True,None])
def test_preflight_rejects_invalid_available_capacity(tmp_path,monkeypatch,free):
    monkeypatch.setattr("pyweb.upgrade_space.disk_usage",lambda path:Usage(100000,0,free))
    with pytest.raises(ValueError,match="Invalid filesystem available capacity"):
        check_upgrade_space(tmp_path,"backend",{"main.py":b"new"})
    assert not (tmp_path/".mss").exists()


@pytest.mark.parametrize("fragment,block",[(0,0),(-1,4096),(0,-1)])
def test_posix_geometry_rejects_invalid_sizes(tmp_path,monkeypatch,fragment,block):
    import os
    from types import SimpleNamespace
    from pyweb.upgrade_space import _allocation_unit
    if os.name=="nt":pytest.skip("POSIX geometry")
    monkeypatch.setattr(os,"statvfs",lambda path:SimpleNamespace(f_frsize=fragment,f_bsize=block),raising=False)
    with pytest.raises(ValueError,match="Invalid filesystem allocation unit"):
        _allocation_unit(tmp_path)


def test_empty_upgrade_plan_requires_no_storage(tmp_path,monkeypatch):
    def unexpected(path):
        raise AssertionError("Empty plan must not query disk capacity")
    monkeypatch.setattr("pyweb.upgrade_space.disk_usage",unexpected)
    assert check_upgrade_space(tmp_path,"backend",{})==[]
    assert not (tmp_path/".mss").exists()


def test_preflight_rejects_hardlinked_destination(tmp_path):
    import os
    original=tmp_path/"original.py"
    original.write_bytes(b"old")
    target=tmp_path/"main.py"
    try:os.link(original,target)
    except (OSError,NotImplementedError):pytest.skip("Hardlinks unavailable")
    with pytest.raises(ValueError,match="hardlinked upgrade destination"):
        check_upgrade_space(tmp_path,"backend",{target:b"new"})
    assert original.read_bytes()==target.read_bytes()==b"old"
    assert not (tmp_path/".mss").exists()


def test_preflight_rejects_oversized_estimated_metadata(tmp_path,monkeypatch):
    import json
    original=json.dumps
    def oversized(value,*args,**kwargs):
        if value=="main.py":return "x"*(16*1024*1024)
        return original(value,*args,**kwargs)
    monkeypatch.setattr(json,"dumps",oversized)
    with pytest.raises(ValueError,match="Estimated upgrade metadata exceeds size limit"):
        check_upgrade_space(tmp_path,"backend",{"main.py":b"new"})
    assert not (tmp_path/".mss").exists()


def test_capacity_exact_boundary_and_one_byte_shortfall(tmp_path,monkeypatch):
    monkeypatch.setenv("PYWEB_BACKUP_FREE_RESERVE_BYTES","1024")
    monkeypatch.setattr("pyweb.upgrade_space._allocation_unit",lambda path:4096)
    monkeypatch.setattr("pyweb.upgrade_space.disk_usage",lambda path:Usage(10**9,0,10**9))
    changes={"main.py":b"new"}
    needed=check_upgrade_space(tmp_path,"backend",changes)[0]["required_bytes"]
    monkeypatch.setattr("pyweb.upgrade_space.disk_usage",lambda path:Usage(10**9,0,needed))
    assert check_upgrade_space(tmp_path,"backend",changes)[0]["headroom_bytes"]==0
    monkeypatch.setattr("pyweb.upgrade_space.disk_usage",lambda path:Usage(10**9,0,needed-1))
    with pytest.raises(ValueError,match="shortfall=1 bytes"):
        check_upgrade_space(tmp_path,"backend",changes)
    assert not (tmp_path/".mss").exists()
    assert not (tmp_path/"main.py").exists()


def test_preflight_checks_each_filesystem_independently(tmp_path,monkeypatch):
    frontend=tmp_path/"frontend"
    frontend.mkdir()
    monkeypatch.setenv("PYWEB_BACKUP_FREE_RESERVE_BYTES","1024")
    monkeypatch.setattr("pyweb.upgrade_space._storage_device",lambda path:2 if path==frontend else 1)
    monkeypatch.setattr("pyweb.upgrade_space._allocation_unit",lambda path:65536 if path==frontend else 4096)
    monkeypatch.setattr("pyweb.upgrade_space.disk_usage",lambda path:Usage(10**9,0,10**9))
    rows=check_upgrade_space(tmp_path,"frontend",{frontend/"asset.js":b"new"})
    assert len(rows)==2
    by_path={row["path"]:row for row in rows}
    assert by_path[str(frontend)]["breakdown"]["replacement_bytes"]==2*65536
    assert all(row["breakdown"]["reserve_bytes"]==1024 for row in rows)
    monkeypatch.setattr("pyweb.upgrade_space.disk_usage",lambda path:Usage(10**9,0,1 if path==frontend else 10**9))
    with pytest.raises(ValueError,match="Insufficient free disk space"):
        check_upgrade_space(tmp_path,"frontend",{frontend/"asset.js":b"new"})
    assert not (frontend/"asset.js").exists()


def test_structured_capacity_failure(tmp_path,monkeypatch):
    from pyweb.upgrade_space import InsufficientUpgradeSpace
    monkeypatch.setenv("PYWEB_BACKUP_FREE_RESERVE_BYTES","0")
    monkeypatch.setattr("pyweb.upgrade_space._allocation_unit",lambda path:4096)
    monkeypatch.setattr("pyweb.upgrade_space.disk_usage",lambda path:Usage(100000,99999,1))
    with pytest.raises(InsufficientUpgradeSpace) as error:
        check_upgrade_space(tmp_path,"backend",{"main.py":b"new"})
    failure=error.value
    assert isinstance(failure,ValueError)
    assert failure.free_bytes==1
    assert failure.shortfall_bytes==failure.required_bytes-1
    assert sum(failure.breakdown.values())==failure.required_bytes
    assert failure.path==str(tmp_path.resolve())


def test_preflight_rejects_non_file_backup_ignore(tmp_path):
    from pyweb.upgrade_backups import backup_directory
    backup=backup_directory(tmp_path,"backend",create=True)
    (backup.parent/".gitignore").mkdir()
    with pytest.raises(ValueError,match="Invalid backup ignore file"):
        check_upgrade_space(tmp_path,"backend",{"main.py":b"new"})
    assert (backup.parent/".gitignore").is_dir()


@pytest.mark.parametrize("exists",[True,False])
def test_preflight_rejects_concurrent_destination_change(tmp_path,monkeypatch,exists):
    live=tmp_path/"main.py"
    if exists:live.write_bytes(b"old")
    def capacity(path):
        live.write_bytes(b"external edit")
        return Usage(10**9,0,10**9)
    monkeypatch.setattr("pyweb.upgrade_space.disk_usage",capacity)
    with pytest.raises(ValueError,match="destination changed during capacity estimation"):
        check_upgrade_space(tmp_path,"backend",{live:b"new"})
    assert live.read_bytes()==b"external edit"
    assert not (tmp_path/".mss").exists()


def test_preflight_rejects_concurrent_extra_backup_change(tmp_path,monkeypatch):
    live=tmp_path/"main.py"
    live.write_bytes(b"old")
    def capacity(path):
        live.write_bytes(b"external edit")
        return Usage(10**9,0,10**9)
    monkeypatch.setattr("pyweb.upgrade_space.disk_usage",capacity)
    with pytest.raises(ValueError,match="changed during capacity estimation"):
        check_upgrade_space(tmp_path,"backend",{},extra_backups=[live])
    assert live.read_bytes()==b"external edit"
    assert not (tmp_path/".mss").exists()


def test_preflight_detects_storage_device_change(tmp_path,monkeypatch):
    from pyweb import upgrade_space
    device=[1]
    monkeypatch.setattr(upgrade_space,"_storage_device",lambda path:device[0])
    def capacity(path):
        device[0]=2
        return Usage(10**9,0,10**9)
    monkeypatch.setattr(upgrade_space,"disk_usage",capacity)
    with pytest.raises(ValueError,match="filesystem changed during estimation"):
        check_upgrade_space(tmp_path,"backend",{"main.py":b"new"})
    assert not (tmp_path/".mss").exists()


def test_preflight_detects_replaced_storage_directory(tmp_path,monkeypatch):
    folder=tmp_path/"frontend"
    folder.mkdir()
    def capacity(path):
        if folder.exists() and not (tmp_path/"original").exists():
            folder.rename(tmp_path/"original")
            folder.mkdir()
        return Usage(10**9,0,10**9)
    monkeypatch.setattr("pyweb.upgrade_space.disk_usage",capacity)
    with pytest.raises(ValueError,match="directory identity changed"):
        check_upgrade_space(tmp_path,"frontend",{folder/"asset.js":b"new"})
    assert not (folder/"asset.js").exists()


def test_preflight_detects_new_storage_ancestor(tmp_path,monkeypatch):
    folder=tmp_path/"new-folder"
    def capacity(path):
        folder.mkdir(exist_ok=True)
        return Usage(10**9,0,10**9)
    monkeypatch.setattr("pyweb.upgrade_space.disk_usage",capacity)
    with pytest.raises(ValueError,match="directory appeared during estimation"):
        check_upgrade_space(tmp_path,"frontend",{folder/"asset.js":b"new"})
    assert folder.is_dir()
    assert not (folder/"asset.js").exists()


def test_preflight_rejects_hardlinked_backup_ignore(tmp_path):
    import os
    from pyweb.upgrade_backups import backup_directory
    directory=backup_directory(tmp_path,"backend",create=True)
    original=tmp_path/"original-ignore"
    original.write_bytes(b"keep")
    try:os.link(original,directory.parent/".gitignore")
    except (OSError,NotImplementedError):pytest.skip("Hardlinks unavailable")
    with pytest.raises(ValueError,match="Invalid backup ignore file"):
        check_upgrade_space(tmp_path,"backend",{"main.py":b"new"})
    assert original.read_bytes()==b"keep"


def test_preflight_rejects_oversized_backup_ignore(tmp_path):
    from pyweb.upgrade_backups import backup_directory
    directory=backup_directory(tmp_path,"backend",create=True)
    ignore=directory.parent/".gitignore"
    ignore.write_bytes(b"x"*(1024*1024+1))
    with pytest.raises(ValueError,match="Backup ignore file exceeds size limit"):
        check_upgrade_space(tmp_path,"backend",{"main.py":b"new"})
    assert ignore.stat().st_size==1024*1024+1
