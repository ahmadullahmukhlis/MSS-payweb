import importlib.util
import tomllib
from pathlib import Path
from fastapi import FastAPI

def test_companion_exports_and_allowlisted_context(tmp_path):
    root=Path(__file__).resolve().parents[1]
    pkg=root/"packages/boost"
    core=tomllib.loads((root/"pyproject.toml").read_text())["project"]
    meta=tomllib.loads((pkg/"pyproject.toml").read_text())["project"]
    assert meta["version"]==core["version"]
    assert meta["dependencies"]==["mss-pyweb=="+core["version"]]
    spec=importlib.util.spec_from_file_location("mss_pyweb_boost",pkg/"src/mss_pyweb_boost/__init__.py")
    mod=importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    assert set(mod.__all__)=={"ProjectContext","context_tools","boost_server","run_stdio"}
    (tmp_path/"docs").mkdir()
    (tmp_path/"docs"/"guide.md").write_text("Guide")
    (tmp_path/".env").write_text("PRIVATE")
    context=mod.ProjectContext(tmp_path,documents=["docs/guide.md"])
    tools={tool.name:tool.handler for tool in mod.context_tools(context,FastAPI())}
    assert tools["documentation"]()=={"docs/guide.md":"Guide"}
    assert tools["routes"]()=={}
