import importlib.util
from pathlib import Path
import pytest

SPEC=importlib.util.spec_from_file_location("beta_starter_smoke",Path(__file__).resolve().parents[1]/"scripts"/"beta_starter_smoke.py")
smoke=importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(smoke)


def test_clean_environment_does_not_use_existing_project_credentials():
    env={"PATH":"/bin","APP_KEY":"secret","DATABASE_URL":"production","PYWEB_QUEUE_HISTORY":"true","MAIL_PASSWORD":"secret","HOME":"/tmp"}
    assert smoke.clean_environment(env)=={"PATH":"/bin","HOME":"/tmp"}


def test_missing_or_empty_workspace_asset_fails_gate(tmp_path):
    public=tmp_path/"frontend"/"public"
    public.mkdir(parents=True)
    with pytest.raises(RuntimeError,match="Missing or empty starter asset"):
        smoke.check_assets(tmp_path)
    for name in smoke.ASSETS:
        (public/name).write_text("asset")
    smoke.check_assets(tmp_path)
    (public/"mss-workspace.js").write_bytes(b"")
    with pytest.raises(RuntimeError,match="mss-workspace.js"):
        smoke.check_assets(tmp_path)


def test_smoke_runs_migrations_twice_and_checks_api(tmp_path,monkeypatch):
    calls=[]
    def run(command,cwd,env,timeout=180):
        calls.append(command)
        if "new" in command:
            public=cwd/"beta_angular"/"frontend"/"public"
            public.mkdir(parents=True)
            for name in smoke.ASSETS:(public/name).write_text("asset")
    monkeypatch.setattr(smoke,"run",run)
    smoke.smoke("angular",tmp_path,{})
    assert sum("migrate" in command for command in calls)==2
    assert calls[-1][-1]==smoke.HEALTH_CHECK
