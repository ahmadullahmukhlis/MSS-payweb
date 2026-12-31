from pathlib import Path


def test_publish_workflow_checks_runtime_version_before_artifact_upload():
    workflow=(Path(__file__).resolve().parents[1]/".github/workflows/publish.yml").read_text()
    assert 'runtime = Path("src/pyweb/__init__.py")' in workflow
    assert "runtime.write_text(updated)" in workflow
    assert workflow.index("scripts/beta_starter_smoke.py")<workflow.index("Upload distributions")
