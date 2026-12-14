import importlib.util
import json
from pathlib import Path
import subprocess
import tomllib
import pytest
from pyweb.mix import AssetBuild, versioned_asset

def setup_project(tmp_path):
    frontend = tmp_path / "frontend"
    frontend.mkdir()
    (frontend / "package.json").write_text(json.dumps({"scripts": {"build": "vite build"}}))
    output = frontend / "dist"
    output.mkdir()
    (output / "app.js").write_text("console.log('hello')")
    return AssetBuild(tmp_path), output

def test_build_uses_fixed_script_and_workspace(tmp_path):
    build, _ = setup_project(tmp_path)
    calls = []
    def runner(argv, **kwargs):
        calls.append((argv, kwargs))
        return subprocess.CompletedProcess(argv, 0)
    assert build.run(runner=runner).returncode == 0
    assert calls == [(["npm", "run", "build"], {"cwd": tmp_path / "frontend", "check": True, "timeout": 300})]
    with pytest.raises(ValueError):
        build.run(mode="--evil", runner=runner)
    with pytest.raises(ValueError):
        build.run(mode="watch", runner=runner)
    assert len(calls) == 1

def test_content_version_and_bounds(tmp_path):
    build, output = setup_project(tmp_path)
    first = build.manifest(["app.js"])
    assert versioned_asset(first, "app.js").startswith("/app.js?id=")
    (output / "app.js").write_text("changed")
    assert build.manifest(["app.js"]) != first
    with pytest.raises(ValueError):
        build.manifest(["app.js"], max_bytes=1)
    with pytest.raises(KeyError):
        versioned_asset(first, "missing.css")
    with pytest.raises(ValueError):
        versioned_asset({"app.js": "https://example.org/"}, "app.js")

def test_manifest_rejects_traversal_secrets_and_links(tmp_path):
    build, output = setup_project(tmp_path)
    (output / ".env").write_text("secret")
    (output / "alias.js").symlink_to(output / "app.js")
    for names in (["../package.json"], [".env"], ["alias.js"], ["app.js", "app.js"]):
        with pytest.raises(ValueError):
            build.manifest(names)

def test_package_contract():
    root = Path(__file__).resolve().parents[1] / "packages" / "mix"
    project = tomllib.loads((root / "pyproject.toml").read_text())["project"]
    assert "mss-pyweb==" + project["version"] in project["dependencies"]
    spec = importlib.util.spec_from_file_location("mss_pyweb_mix", root / "src" / "mss_pyweb_mix" / "__init__.py")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    assert module.__all__ == ["AssetBuild", "versioned_asset"]
    assert module.AssetBuild is AssetBuild
    assert module.versioned_asset is versioned_asset
