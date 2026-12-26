import os
import subprocess
import sys
from pyweb.upgrade_backups import create_backup,complete_backup

def invoke(root,*args):
    return subprocess.run([sys.executable,"-c","from pyweb.cli import main; main()",*args],cwd=root,capture_output=True,text=True,timeout=45)

def test_backup_cli_round_trip(tmp_path):
    live=tmp_path/"main.py"
    live.write_text("value=2\n")
    backup=create_backup(tmp_path,"backend")
    (backup/"main.py").write_text("value=1\n")
    complete_backup(backup)
    listing=invoke(tmp_path,"backup:list","--kind","backend")
    assert listing.returncode==0,listing.stderr
    assert backup.name in listing.stdout
    verification=invoke(tmp_path,"backup:verify","backend",backup.name)
    assert verification.returncode==0,verification.stderr
    assert "verified" in verification.stdout
    preview=invoke(tmp_path,"backup:restore","backend",backup.name)
    assert preview.returncode==0,preview.stderr
    assert live.read_text()=="value=2\n"
    restored=invoke(tmp_path,"backup:restore","backend",backup.name,"--apply")
    assert restored.returncode==0,restored.stderr
    assert "Safety backup:" in restored.stdout
    assert live.read_text()=="value=1\n"


def test_upgrade_space_option_help(tmp_path):
    for command in ("frontend:update","backend:update"):
        result=invoke(tmp_path,command,"--help")
        assert result.returncode==0,result.stderr
        assert "--estimate-space" in result.stdout
        assert not (tmp_path/".mss").exists()


def test_backend_capacity_preview_is_read_only(tmp_path):
    live=tmp_path/"main.py"
    original=b"app.include_router(auth.router,prefix='/api')\n"
    live.write_bytes(original)
    result=invoke(tmp_path,"backend:update","--estimate-space")
    assert result.returncode==0,result.stderr
    assert "Required bytes:" in result.stdout
    assert "Headroom bytes:" in result.stdout
    assert "backup_bytes=" in result.stdout
    assert live.read_bytes()==original
    assert not (tmp_path/".mss").exists()


def test_frontend_capacity_preview_is_read_only(tmp_path):
    public=tmp_path/"frontend"/"public"
    public.mkdir(parents=True)
    package=public.parent/"package.json"
    package.write_bytes(b"{}")
    workspace=public/"mss-workspace.js"
    workspace.write_bytes(b"// old workspace")
    before={p.relative_to(tmp_path):p.read_bytes() for p in tmp_path.rglob("*") if p.is_file()}
    result=invoke(tmp_path,"frontend:update","--estimate-space")
    assert result.returncode==0,result.stderr
    assert "Required bytes:" in result.stdout
    assert "replacement_bytes=" in result.stdout
    assert {p.relative_to(tmp_path):p.read_bytes() for p in tmp_path.rglob("*") if p.is_file()}==before
    assert not (tmp_path/".mss").exists()


def test_invalid_estimate_policy(tmp_path):
    import pytest
    from pyweb.frontend_update import update_frontend
    from pyweb.backend_update import update_backend
    for update in (update_frontend,update_backend):
        with pytest.raises(ValueError,match="policy"):
            update(tmp_path,estimate_space="yes")
    assert not (tmp_path/".mss").exists()


def test_interrupted_summary_cli(tmp_path):
    from pyweb.upgrade_backups import record_upgrade_changes
    live=tmp_path/"main.py"
    live.write_bytes(b"value=1")
    backup=create_backup(tmp_path,"backend")
    record_upgrade_changes(backup,tmp_path,{live:b"value=2"})
    result=invoke(tmp_path,"backup:inspect-incomplete","backend",backup.name)
    assert result.returncode==0,result.stderr
    assert "Recovery files: 1" in result.stdout
    assert "Missing or invalid original copies: 1" in result.stdout
    assert live.read_bytes()==b"value=1"


def test_report_prints_recovery_error(tmp_path):
    backup=create_backup(tmp_path,"backend")
    (backup/".mss-changes.json").write_text("invalid")
    result=invoke(tmp_path,"backup:report","--kind","backend","--inspect-incomplete")
    assert result.returncode==0,result.stderr
    assert "Recovery error: Invalid change inventory" in result.stdout


def test_report_prints_future_completion_timestamp(tmp_path):
    import time
    backup=create_backup(tmp_path,"backend")
    complete_backup(backup)
    future=time.time()+3600
    os.utime(backup/".mss-complete",(future,future))
    result=invoke(tmp_path,"backup:report","--kind","backend","--max-age-hours","24")
    assert "Future completion timestamp:" in result.stdout
    assert backup.name in result.stdout
    assert backup.exists()


def test_report_cli_displays_storage_query_error(tmp_path,monkeypatch,capsys):
    import shutil
    import pytest
    from pyweb.cli import main
    from pyweb.upgrade_backups import backup_directory
    directory=backup_directory(tmp_path,"backend",create=True)
    original=shutil.disk_usage
    def query(path):
        if path==directory:raise OSError("capacity unavailable")
        return original(path)
    monkeypatch.setattr(shutil,"disk_usage",query)
    monkeypatch.chdir(tmp_path)
    with pytest.raises(SystemExit) as error:
        main(["backup:report","--kind","backend","--min-free-bytes","1"])
    assert error.value.code==1
    assert "Storage capacity unavailable: backend capacity unavailable" in capsys.readouterr().out
