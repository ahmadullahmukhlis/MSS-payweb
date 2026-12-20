"""Native logical database backup; restore only to a deliberately selected empty target."""
import os
import json
import sys
import shutil
import subprocess
from pathlib import Path
from .cli_database_backup import existing_file

def native_command(url, action):
    backend=url.get_backend_name()
    if backend not in ("postgresql","mysql"):
        raise ValueError("Expected PostgreSQL or MySQL")
    if url.query:
        raise ValueError("Native backup does not support URL query options; configure the native client securely")
    if not url.database or not url.username or not url.host:
        raise ValueError("Explicit database name, username and host are required")
    # Restrict database identifiers rather than relying on client option parsing.
    import re
    if not re.fullmatch(r"[A-Za-z0-9_][A-Za-z0-9_.-]{0,62}",url.database):
        raise ValueError("Unsupported database identifier")
    env=os.environ.copy()
    if backend=="postgresql":
        env.update(PGHOST=url.host,PGPORT=str(url.port or 5432),PGUSER=url.username,PGDATABASE=url.database)
        if url.password is not None:env["PGPASSWORD"]=url.password
        else:env.pop("PGPASSWORD",None)
        if action=="backup":args=["pg_dump","--no-password","--format=custom","--no-owner","--no-acl"]
        elif action=="restore":args=["pg_restore","--no-password","--single-transaction","--exit-on-error","--no-owner","--no-acl","--dbname="+url.database]
        else:raise ValueError("Unknown backup operation")
    else:
        if url.password is not None:env["MYSQL_PWD"]=url.password
        else:env.pop("MYSQL_PWD",None)
        common=["--no-defaults","--protocol=TCP","--host="+url.host,"--port="+str(url.port or 3306),"--user="+url.username]
        if action=="backup":args=["mysqldump",*common,"--single-transaction","--quick","--no-tablespaces","--",url.database]
        elif action=="restore":args=["mysql",*common,"--binary-mode","--database="+url.database]
        else:raise ValueError("Unknown backup operation")
    tool=shutil.which(args[0])
    if tool is None:raise ValueError("Required database client is not installed: "+args[0])
    args[0]=tool
    return args,env

def _execute(args,env,**kwargs):
    # Do not print raw native error output: it can include sensitive database content.
    result=subprocess.run(args,env=env,stderr=subprocess.DEVNULL,check=False,**kwargs)
    if result.returncode:
        raise ValueError("Native database utility failed (exit "+str(result.returncode)+")")

def native_backup(url,destination):
    args,env=native_command(url,"backup")
    destination=Path(destination).absolute()
    fd=os.open(destination,os.O_WRONLY|os.O_CREAT|os.O_EXCL,0o600)
    try:
        with os.fdopen(fd,"wb") as output:
            _execute(args,env,stdin=subprocess.DEVNULL,stdout=output)
            output.flush()
            os.fsync(output.fileno())
        size=destination.stat().st_size
        if not size:raise ValueError("Native database backup is empty")
    except BaseException:
        destination.unlink(missing_ok=True)
        raise
    return {"operation":"backup","backend":url.get_backend_name(),"size_bytes":size,"verified":False}

def native_restore(url,source,*,confirmed=False,empty_target=False):
    if not confirmed or not empty_target:
        raise ValueError("Restore requires --yes and --empty-target")
    source=existing_file(source)
    if not source.stat().st_size:raise ValueError("Backup is empty")
    args,env=native_command(url,"restore")
    # Check the target using the configured driver before invoking the client.
    # This is not a lock: the operator must isolate the target from concurrent writers.
    from sqlalchemy import create_engine, inspect
    engine=create_engine(url)
    try:
        inspector=inspect(engine)
        if inspector.get_table_names() or inspector.get_view_names():
            raise ValueError("Restore target contains tables or views")
    finally:
        engine.dispose()
    with source.open("rb") as input_file:
        _execute(args,env,stdin=input_file,stdout=subprocess.DEVNULL)
    return {"operation":"restore","backend":url.get_backend_name(),"size_bytes":source.stat().st_size,"verified":False}

def show_native_result(result,*,as_json=False,stream=None):
    stream=sys.stdout if stream is None else stream
    if as_json:print(json.dumps(result),file=stream)
    else:
        print("MSS PayWeb · "+result["backend"]+" "+result["operation"],file=stream)
        print("Native utility completed successfully",file=stream)
        print("Independent restore and data validation required",file=stream)
    return 0
