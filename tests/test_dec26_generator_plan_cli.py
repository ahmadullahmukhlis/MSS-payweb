import json

import pytest

from pyweb.cli import main


@pytest.fixture
def project(tmp_path, monkeypatch):
    (tmp_path / "main.py").write_text("")
    monkeypatch.chdir(tmp_path)
    return tmp_path


def export(capsys):
    assert main(["make:controller", "OrderController", "--resource",
                 "--plan-out", "review.json", "--json"]) == 0
    return json.loads(capsys.readouterr().out)


def test_export_no_source_files(project, capsys):
    report = export(capsys)
    assert report["ready"] and report["manifest"] == "review.json"
    assert len(report["digest"]) == 64
    assert (project / "review.json").is_file()
    assert not (project / "app").exists()


def test_review_and_apply(project, capsys):
    report = export(capsys)
    assert main(["make:plan-review", "review.json", "--digest", report["digest"], "--json"]) == 0
    reviewed = json.loads(capsys.readouterr().out)
    assert reviewed["digest"] == report["digest"]
    assert main(["make:plan-apply", "review.json", "--digest", report["digest"], "--json"]) == 0
    assert (project / "app/controllers/OrderController.py").is_file()


def test_review_conflict(project, capsys):
    export(capsys)
    target = project / "app/controllers/OrderController.py"
    target.parent.mkdir(parents=True)
    target.write_text("existing")
    assert main(["make:plan-review", "review.json", "--json"]) == 1
    assert target.read_text() == "existing"


def test_export_migration_exact_path(project, capsys):
    assert main(["make:migration", "Example", "--plan-out", "review.json", "--json"]) == 0
    report = json.loads(capsys.readouterr().out)
    path = report["files"][0]["path"]
    assert main(["make:plan-apply", "review.json", "--digest", report["digest"]]) == 0
    assert (project / path).is_file()


def test_wrong_digest(project, capsys):
    export(capsys)
    with pytest.raises(SystemExit):
        main(["make:plan-apply", "review.json", "--digest", "0"*64])
    assert not (project / "app").exists()


def test_manifest_no_overwrite(project, capsys):
    export(capsys)
    raw = (project / "review.json").read_bytes()
    with pytest.raises(SystemExit):
        main(["make:model", "Product", "--plan-out", "review.json"])
    assert (project / "review.json").read_bytes() == raw
