import json

from pyweb.scaffold import frontend


def test_angular_starter_scopes_security_overrides(tmp_path):
    frontend(tmp_path, "angular")
    manifest = json.loads((tmp_path / "frontend" / "package.json").read_text())
    assert manifest["overrides"]["pacote"]["glob"] == "^14.0.9"
    assert manifest["overrides"]["pacote"]["minimatch"] == "^11.0.10"
    assert "glob" not in manifest["overrides"]
    assert "minimatch" not in manifest["overrides"]
    assert manifest["devDependencies"]["@angular/cli"].startswith("^21.")
    assert manifest["dependencies"]["@angular/core"].startswith("^21.")


def test_angular_starter_exposes_full_and_production_audits(tmp_path):
    frontend(tmp_path, "angular")
    scripts = json.loads((tmp_path / "frontend" / "package.json").read_text())["scripts"]
    assert scripts["audit:dependencies"] == "npm audit"
    assert scripts["audit:production"] == "npm audit --omit=dev"
    assert scripts["build"] == "ng build"
