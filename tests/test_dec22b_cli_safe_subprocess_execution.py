import sys,pytest
import pyweb.cli_safe_subprocess_execution as m
def options(root):return {"cwd":root,"root":root,"allowed":[sys.executable],"timeout":5}
def command(root):return {"argv":[sys.executable,"-c","pass"],**options(root)}
def test_environment():assert m.subprocess_environment({"X":"1","SECRET":"2"},["X"])=={"X":"1"}
def test_plan(tmp_path):assert m.subprocess_policy_plan(**command(tmp_path))["env"]=={}
def test_execute(tmp_path):assert m.subprocess_execute_plan(m.subprocess_policy_plan(**command(tmp_path)))["success"]
def test_run(tmp_path):assert m.subprocess_run_policy(**command(tmp_path))["returncode"]==0
def test_require(tmp_path):
    with pytest.raises(RuntimeError):m.subprocess_require_policy([sys.executable,"-c","raise SystemExit(1)"],**options(tmp_path))
def test_plans(tmp_path):
    with pytest.raises(ValueError):m.subprocess_batch_plans([command(tmp_path)],total_timeout=1)
def test_batch(tmp_path):assert len(m.subprocess_batch_run([command(tmp_path)])["reports"])==1
def test_summary():assert not m.subprocess_batch_summary({"reports":[{"success":True}],"skipped":1})["success"]
def test_redacted(tmp_path):assert "pass" not in str(m.subprocess_redacted_plan(**command(tmp_path)))
def test_required_batch(tmp_path):assert m.subprocess_require_batch([command(tmp_path)])["skipped"]==0
