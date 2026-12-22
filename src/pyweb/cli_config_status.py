"""Inspect configuration cache metadata without reading configuration values."""
from pathlib import Path
import stat
import json
import sys
from datetime import datetime, timezone
from .config_cache import Config
from .cli_presentation import color_enabled, paint

def cache_status(root="."):
    root=Path(root)
    path=Config.cache_path(root)
    try: metadata=path.lstat()
    except FileNotFoundError:
        return {"status":"uncached","source_files":sum(p.is_file() for p in (root/"config").glob("*.json"))}
    count=sum(p.is_file() for p in (root/"config").glob("*.json"))
    if not stat.S_ISREG(metadata.st_mode):
        return {"status":"invalid","source_files":count}
    newer=any(p.is_file() and p.stat().st_mtime_ns>metadata.st_mtime_ns for p in (root/"config").glob("*.json"))
    return {"status":"cached","source_files":count,"size_bytes":metadata.st_size,"owner_only":not bool(metadata.st_mode & 0o077),"modified_utc":datetime.fromtimestamp(metadata.st_mtime,timezone.utc).isoformat(),"newer_source_files":newer}

def show_cache_status(root=".",*,as_json=False,color_mode=None,stream=None):
    stream=sys.stdout if stream is None else stream
    result=cache_status(root)
    if as_json:print(json.dumps(result),file=stream)
    else:
        color=color_enabled(stream,color_mode)
        print(paint("MSS PayWeb · Configuration cache","1;32",color),file=stream)
        print(file=stream)
        for key,value in result.items():
            print("  "+key.replace("_"," ").capitalize().ljust(24)+str(value),file=stream)
        print(file=stream)
        print("Metadata only; cache contents and configuration values are not displayed.",file=stream)
    return int(result["status"]=="invalid" or result.get("owner_only") is False)

def cache_metadata_age(metadata,now):
    from datetime import datetime,timezone
    if now.tzinfo is None:
        raise ValueError("timezone-aware clock required")
    modified=metadata.get("modified_utc")
    if not modified:
        return None
    if isinstance(modified,str):
        modified=datetime.fromisoformat(modified.replace("Z","+00:00"))
    if modified.tzinfo is None:
        modified=modified.replace(tzinfo=timezone.utc)
    return max(0,(now-modified).total_seconds())

def cache_freshness_policy(metadata,now,*,max_age_seconds=3600,owner_only=True):
    if max_age_seconds<0:
        raise ValueError("negative freshness limit")
    age=cache_metadata_age(metadata,now)
    reasons=[]
    if metadata.get("status")!="cached": reasons.append("not_cached")
    if metadata.get("newer_source_files"): reasons.append("source_changed")
    if owner_only and not metadata.get("owner_only"): reasons.append("permissions")
    if age is None or age>max_age_seconds: reasons.append("age")
    return {"ready":not reasons,"age_seconds":age,"reasons":tuple(reasons)}

def cache_metadata_compare(before,after):
    keys=("status","source_files","size_bytes","owner_only","modified_utc","newer_source_files")
    return {k:(before.get(k),after.get(k)) for k in keys if before.get(k)!=after.get(k)}

def cache_metadata_snapshot(metadata):
    return {k:metadata[k] for k in ("status","source_files","size_bytes","owner_only","modified_utc","newer_source_files") if k in metadata}

def cache_snapshot_digest(metadata):
    import hashlib,json
    return hashlib.sha256(json.dumps(cache_metadata_snapshot(metadata),sort_keys=True,default=str).encode()).hexdigest()

def cache_freshness_require(metadata,now,**policy):
    result=cache_freshness_policy(metadata,now,**policy)
    if not result["ready"]:
        raise ValueError("configuration cache is not ready")
    return result

def cache_fleet_status(roots):
    return {str(root):cache_metadata_snapshot(cache_status(root)) for root in roots}

def cache_fleet_readiness(snapshots,now,**policy):
    return {name:cache_freshness_policy(metadata,now,**policy) for name,metadata in snapshots.items()}

def cache_fleet_summary(snapshots,now,**policy):
    report=cache_fleet_readiness(snapshots,now,**policy)
    return {"total":len(report),"ready":sum(v["ready"] for v in report.values()),"blocked":tuple(k for k,v in report.items() if not v["ready"])}

def cache_freshness_exit_code(metadata,now,**policy):
    return 0 if cache_freshness_policy(metadata,now,**policy)["ready"] else 1
