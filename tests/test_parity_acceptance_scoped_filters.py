"""Regression tests for scoped parity acceptance and evidence provenance."""
import importlib.util
import json
from pathlib import Path

import pytest

spec = importlib.util.spec_from_file_location(
    "scoped_parity_acceptance", Path(__file__).resolve().parents[1] / "scripts/parity_acceptance.py"
)
acceptance = importlib.util.module_from_spec(spec)
spec.loader.exec_module(acceptance)


@pytest.fixture
def ledger():
    return {
        "schema_version": 1,
        "target": "Laravel",
        "items": [
            {"id": "orm.query", "group": "orm", "kind": "core", "status": "gap",
             "criterion": "query", "evidence": "source"},
            {"id": "orm.model", "group": "orm", "kind": "core", "status": "verified",
             "criterion": "model", "evidence": "source",
             "verification": {"commit": "a" * 40,
                              "run": "https://github.com/example/framework/actions/runs/42",
                              "checks": "pytest"}},
            {"id": "cashier.billing", "group": "cashier", "kind": "package",
             "status": "unassessed", "criterion": "billing", "evidence": "source"},
        ],
    }


def test_combined_filters(ledger):
    result = acceptance.summary(ledger, "orm", kind="core", statuses=["gap"], ids=["orm.query"])
    assert result["criteria"] == 1
    assert result["remaining_acceptance"] == 1


def test_repeatable_statuses(ledger):
    assert len(acceptance.select_items(ledger, statuses=["gap", "verified"])) == 2


@pytest.mark.parametrize("filters", [{"group": "missing"}, {"kind": "wrong"},
                                     {"statuses": ["invalid"]}, {"ids": ["orm.missing"]}])
def test_invalid_filters(ledger, filters):
    with pytest.raises(ValueError):
        acceptance.select_items(ledger, **filters)


def test_empty_selection(ledger):
    with pytest.raises(ValueError, match="No matching"):
        acceptance.summary(ledger, "orm", kind="package")


def test_repository_provenance(ledger):
    assert acceptance.evidence_issues(ledger, "EXAMPLE/Framework") == []
    assert acceptance.evidence_issues(ledger, "example/another")[0]["id"] == "orm.model"


def test_schema_version_boolean(ledger):
    ledger["schema_version"] = True
    with pytest.raises(ValueError):
        acceptance.validate(ledger)


def test_cli_list_and_incomplete(ledger, tmp_path, capsys):
    path = tmp_path / "inventory.json"
    path.write_text(json.dumps(ledger), encoding="utf-8")
    result = acceptance.main(["--inventory", str(path), "--status", "gap", "--list", "--require-complete"])
    assert result == 1
    assert json.loads(capsys.readouterr().out)["items"][0]["id"] == "orm.query"


def test_cli_wrong_repository(ledger, tmp_path, capsys):
    path = tmp_path / "inventory.json"
    path.write_text(json.dumps(ledger), encoding="utf-8")
    assert acceptance.main(["--inventory", str(path), "--repository", "example/another"]) == 1
    assert len(json.loads(capsys.readouterr().out)["evidence_issues"]) == 1
