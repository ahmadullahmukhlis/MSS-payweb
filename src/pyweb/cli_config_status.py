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
