"""Isolated SQLite recovery drill for authenticated backup bundles."""
import json
import sqlite3
import sys
import tempfile
import time
from contextlib import closing
from pathlib import Path
from .cli_backup_bundle import verify_bundle, _private_directory
from .cli_backup_crypto import load_key
from .cli_backup_stream import decrypt_stream
from .cli_database_backup import existing_file, copy_database, verify_database
from .cli_backup_inventory import checksum

def recovery_drill(source,key_file,workspace):
    start=time.monotonic()
    source=existing_file(source)
    workspace=_private_directory(workspace)
    report=verify_bundle(source,key_file)
    if report["backend"]!="sqlite":
        raise ValueError("Recovery drills currently support SQLite bundles only")
    original_digest=checksum(source)
    cipher=load_key(key_file)
    with tempfile.TemporaryDirectory(prefix=".pyweb-recovery-",dir=workspace) as name:
        root=Path(name)
        # Snapshot ciphertext and its manifest in the private workspace.
        # Verify the exact snapshot before materializing its contents.
        import shutil
        encrypted=root/source.name
        shutil.copyfile(source,encrypted)
        shutil.copyfile(existing_file(source.with_name(source.name+".manifest")),root/(source.name+".manifest"))
        snapshot=verify_bundle(encrypted,key_file)
        if snapshot["backend"]!="sqlite" or checksum(encrypted)!=original_digest:
            raise ValueError("Backup changed during recovery preparation")
        plaintext=root/"recovered-source.db"
        import os
        fd=os.open(plaintext,os.O_WRONLY|os.O_CREAT|os.O_EXCL,0o600)
        with os.fdopen(fd,"wb") as dst, encrypted.open("rb") as src:
            decrypt_stream(src,dst,cipher)
        verify_database(plaintext)
        restored=root/"restored.db"
        copy_database(plaintext,restored)
        with closing(sqlite3.connect(restored.as_uri()+"?mode=ro",uri=True)) as db:
            db.execute("PRAGMA trusted_schema=OFF")
            table_count=db.execute("SELECT count(*) FROM sqlite_schema WHERE type='table' AND name NOT LIKE 'sqlite_%'").fetchone()[0]
            foreign_key_violations=sum(1 for _ in db.execute("PRAGMA foreign_key_check"))
    return {"backend":"sqlite","bundle_authenticated":True,"restore_integrity_verified":True,"table_count":table_count,"foreign_key_violations":foreign_key_violations,"passed":foreign_key_violations==0,"elapsed_seconds":round(time.monotonic()-start,3),"application_recovery_verified":False}

def show_drill(source,key_file,workspace,*,as_json=False,stream=None):
    stream=sys.stdout if stream is None else stream
    result=recovery_drill(source,key_file,workspace)
    if as_json:print(json.dumps(result),file=stream)
    else:
        print("MSS PayWeb · SQLite disaster recovery drill",file=stream)
        for key,value in result.items():print(key.replace("_"," ").capitalize()+": "+str(value),file=stream)
        print("Application-level recovery testing remains required.",file=stream)
    return 0 if result["passed"] else 1

def validate_drill_report(report):
    import math
    required={'backend','bundle_authenticated','restore_integrity_verified','table_count','foreign_key_violations','passed','elapsed_seconds','application_recovery_verified'}
    if not isinstance(report,dict) or set(report)!=required or report['backend']!='sqlite':raise ValueError('Invalid drill report')
    if any(type(report[k]) is not bool for k in ('bundle_authenticated','restore_integrity_verified','passed','application_recovery_verified')) or any(type(report[k]) is not int or report[k]<0 for k in ('table_count','foreign_key_violations')):raise ValueError('Invalid drill evidence')
    t=report['elapsed_seconds']
    if type(t) not in (int,float) or not math.isfinite(t) or t<0 or report['passed']!=(report['bundle_authenticated'] and report['restore_integrity_verified'] and report['foreign_key_violations']==0):raise ValueError('Invalid drill outcome')
    return dict(report)

def drill_policy(*,minimum_tables=1,maximum_seconds=300):
    import math
    if type(minimum_tables) is not int or minimum_tables<0 or type(maximum_seconds) not in (int,float) or not math.isfinite(maximum_seconds) or maximum_seconds<=0:raise ValueError('Invalid drill policy')
    return {'minimum_tables':minimum_tables,'maximum_seconds':maximum_seconds}

def drill_failures(report,**options):
    r=validate_drill_report(report);p=drill_policy(**options)
    return tuple(k for k,failed in [('integrity',not r['passed']),('tables',r['table_count']<p['minimum_tables']),('duration',r['elapsed_seconds']>p['maximum_seconds'])] if failed)

def drill_gate_report(report,**options):
    failures=drill_failures(report,**options)
    return {'passed':not failures,'failures':failures,'application_verified':report['application_recovery_verified']}

def require_drill_gate(report,**options):
    result=drill_gate_report(report,**options)
    if not result['passed']:raise RuntimeError('Recovery drill gate failed')
    return result

def drill_compare(before,after):
    a,b=map(validate_drill_report,(before,after))
    return {'table_delta':b['table_count']-a['table_count'],'violation_delta':b['foreign_key_violations']-a['foreign_key_violations'],'duration_delta':b['elapsed_seconds']-a['elapsed_seconds'],'regressed':a['passed'] and not b['passed']}

def drill_report_digest(report):
    import hashlib
    return hashlib.sha256(json.dumps(validate_drill_report(report),sort_keys=True,separators=(',',':'),allow_nan=False).encode()).hexdigest()

def drill_evidence_document(report):
    return {'report':validate_drill_report(report),'sha256':drill_report_digest(report)}

def verify_drill_evidence(document):
    import hmac
    if not isinstance(document,dict) or set(document)!={'report','sha256'} or not isinstance(document['sha256'],str) or not document['sha256'].isascii() or not hmac.compare_digest(document['sha256'],drill_report_digest(document['report'])):raise ValueError('Drill evidence mismatch')
    return validate_drill_report(document['report'])

def run_gated_drill(source,key_file,workspace,**policy):
    drill_policy(**policy)
    result=recovery_drill(source,key_file,workspace)
    return {'evidence':drill_evidence_document(result),'gate':drill_gate_report(result,**policy)}
