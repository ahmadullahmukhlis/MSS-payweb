from pathlib import Path


def test_frontend_acceptance_tracks_scaffold_and_startup_changes():
    workflow=(Path(__file__).resolve().parents[1]/".github/workflows/frontend-release-acceptance.yml").read_text()
    for path in ("src/pyweb/frontend_update.py","src/pyweb/template_loader.py","src/pyweb/cli.py","src/pyweb/templates/application/**","scripts/beta_starter_smoke.py"):
        assert f"- '{path}'" in workflow
