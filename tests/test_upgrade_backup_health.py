import json
import subprocess
import sys
from pyweb.upgrade_backups import create_backup,complete_backup,backup_report

def test_health_aggregation(tmp_path):
    snapshot=create_backup(tmp_path,"backend")
    complete_backup(snapshot)
    assert backup_report(tmp_path)["healthy"] is None
    assert backup_report(tmp_path,verify=True)["healthy"] is True
    incomplete=create_backup(tmp_path,"backend")
    report=backup_report(tmp_path,verify=True,inspect_incomplete=True)
    assert report["healthy"] is False
    assert report["issues"]==[{"kind":"backend","name":incomplete.name,"reason":"incomplete"}]
    row=next(row for row in report["backups"] if row["name"]==incomplete.name)
    assert row["recovery"]["status"]=="no-inventory"

def test_strict_cli_exit(tmp_path):
    create_backup(tmp_path,"backend")
    result=subprocess.run([sys.executable,"-c","from pyweb.cli import main; raise SystemExit(main())","backup:report","--strict","--json"],cwd=tmp_path,capture_output=True,text=True,timeout=45)
    assert result.returncode==1,result.stderr
    assert json.loads(result.stdout)["healthy"] is False
