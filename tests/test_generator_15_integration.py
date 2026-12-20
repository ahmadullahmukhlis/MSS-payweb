import os
import subprocess
import sys
from pathlib import Path
import pytest
from pyweb.cli import main
from pyweb.cli_generators import write_plan

@pytest.fixture
def project(tmp_path,monkeypatch):
    monkeypatch.chdir(tmp_path)
    Path("main.py").touch()
    return tmp_path

def test_preflight_preserves_all(project):
    target=Path("app/requests/StoreProductRequest.py")
    target.parent.mkdir(parents=True);target.write_text("# keep")
    with pytest.raises(SystemExit):main(["make:model","Product","--all"])
    assert target.read_text()=="# keep"
    assert not Path("app/models/Product.py").exists()
    assert not Path("database/migrations").exists()

def test_symlink(project,tmp_path):
    outside=project/"outside";outside.mkdir()
    (project/"app").symlink_to(outside,target_is_directory=True)
    with pytest.raises(SystemExit):main(["make:model","Product","-m"])
    assert list(outside.iterdir())==[]

def test_legacy_symlink(project):
    outside=project/"outside";outside.mkdir()
    (project/"app").symlink_to(outside,target_is_directory=True)
    with pytest.raises(SystemExit):main(["make:controller","ProductController"])
    assert list(outside.iterdir())==[]

def test_invalid_keyword(project):
    with pytest.raises(SystemExit):main(["make:model","class","-m"])
    assert not Path("app").exists()

def test_invalid_source(project):
    with pytest.raises(SyntaxError):write_plan({"app/first.py":"x=1","app/bad.py":"def"})
    assert not Path("app").exists()

def test_existing_parent_file(project):
    Path("app").write_text("keep")
    with pytest.raises(ValueError):write_plan({"app/child.py":"x=1"})
    assert Path("app").read_text()=="keep"

def test_end_to_end(project):
    assert main(["make:model","Product","--all"])==0
    source=Path(__file__).resolve().parents[1]/"src"
    script="""
from pyweb import Database
from pyweb.migrations import Migrator
from pyweb.cli_generators import run_seeder
from pyweb.generated_routes import mount_generated_routes
from fastapi import FastAPI
from fastapi.testclient import TestClient
from app.models.Product import Product
from database.factories.ProductFactory import ProductFactory
from app.policies.ProductPolicy import ProductPolicy
db=Database('sqlite://')
m=Migrator(db)
assert len(m.upgrade())==1
assert run_seeder(db,'ProductSeeder')==1
with db.transaction() as session:
    item=ProductFactory().create(session,name='Factory')
    assert item.id is not None
assert ProductPolicy().create(object()) is False
app=FastAPI()
mount_generated_routes(app,configurations={'Product':{'db':db,'current_user':lambda:1,'scope':lambda q,u,r:q,'authorize':lambda u,a,v:True}})
client=TestClient(app)
assert len(client.get('/products').json()['data'])==2
response=client.post('/products',json={'name':'Third'})
assert response.status_code==201,response.text
identity=response.json()['id']
assert client.get(f'/products/{identity}').json()['name']=='Third'
assert client.put(f'/products/{identity}',json={'name':'Fourth'}).status_code==200
assert client.delete(f'/products/{identity}').status_code==204
assert m.rollback()
db.engine.dispose()
"""
    env=dict(os.environ,PYTHONPATH=os.pathsep.join([str(project),str(source),os.environ.get("PYTHONPATH","")]))
    subprocess.run([sys.executable,"-c",script],cwd=project,env=env,check=True,timeout=30)

def test_new_project_config(project):
    from pyweb.scaffold import BASE
    assert "routes/generated_config.py" in BASE
    assert "mount_generated_routes" in BASE["main.py"]
