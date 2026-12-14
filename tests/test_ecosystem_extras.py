from pathlib import Path
import tomllib
def test_optional_dependencies_are_declared():
    data=tomllib.loads((Path(__file__).resolve().parents[1]/"pyproject.toml").read_text())["project"]["optional-dependencies"]
    for extra,dist in [("images","Pillow"),("mongodb","pymongo"),("mcp","mcp"),("serverless","mangum")]:
        assert any(item.startswith(dist+">=") for item in data[extra])
    assert any(item.startswith("mongomock>=") for item in data["ecosystem-test"])
