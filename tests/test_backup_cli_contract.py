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
