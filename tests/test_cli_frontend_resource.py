import argparse
import pytest
from pyweb.cli_generators import configure, model_plan, write_plan
from pyweb.cli_generator_preview import preview_plan
from pyweb.cli_frontend_resource import frontend_resource_plan

def test_frontend_model_generation(tmp_path):
    (tmp_path/"main.py").touch()
    parser=argparse.ArgumentParser()
    configure("model",parser)
    args=parser.parse_args(["--frontend"])
    plan=model_plan("Product",args)
    assert "frontend/public/resources/products.js" in plan
    assert "routes/generated/Product.py" in plan
    assert "app/requests/StoreProductRequest.py" in plan
    assert any(p.startswith("database/migrations/") for p in plan)
    assert preview_plan(plan,root=tmp_path)["ready"]
    assert not (tmp_path/"frontend").exists()
    write_plan(plan,root=tmp_path)
    source=(tmp_path/"frontend/public/resources/products.js").read_text()
    assert '"/api/products"' in source
    assert "getToken" in source and "mss-resource-page" in source
    assert "density='xs'" in source
    with pytest.raises(FileExistsError):write_plan(plan,root=tmp_path)

def test_all_does_not_require_frontend():
    parser=argparse.ArgumentParser()
    configure("model",parser)
    assert not any(p.startswith("frontend/") for p in model_plan("Product",parser.parse_args(["--all"])))

@pytest.mark.parametrize("slug",["../escape","/products","https://example.org",""])
def test_invalid_slug(slug):
    with pytest.raises(ValueError):frontend_resource_plan("Product",slug)
