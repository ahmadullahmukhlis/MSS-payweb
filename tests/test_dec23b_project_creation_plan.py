from pyweb.cli_project_wizard import *
KINDS=("api","html","angular")
def test_project_name():
    assert project_name("my-app")=="my-app"

def test_project_frontends():
    assert project_frontends(KINDS)==KINDS

def test_project_frontend_choices():
    assert "Angular" in project_frontend_choices(KINDS)["angular"]

def test_project_frontend():
    assert project_frontend("api",KINDS)=="api"

def test_project_requires_npm():
    assert project_requires_npm("angular") and not project_requires_npm("api")

def test_project_plan():
    assert project_plan("demo","api",KINDS)=={"name":"demo","frontend":"api","install":False}

def test_project_validate_plan():
    assert project_validate_plan(project_plan("demo","api",KINDS),KINDS)["name"]=="demo"

def test_project_plan_review():
    assert project_plan_review(project_plan("demo","api",KINDS),KINDS)[0]=="Project: demo"

def test_project_plan_digest():
    assert len(project_plan_digest(project_plan("demo","api",KINDS),KINDS))==64

def test_project_execute_plan():
    assert project_execute_plan(project_plan("demo","api",KINDS),KINDS,lambda *args:args,confirmed=True)==("demo","api",False)
