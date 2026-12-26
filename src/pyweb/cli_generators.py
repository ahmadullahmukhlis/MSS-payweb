"""Laravel-style generator options, using explicit project-local file plans."""
import ast
import datetime
import keyword
import re
from pathlib import Path

CONTROLLER_FLAGS=[]
MODEL_FLAGS=[]
MODES={}
MODEL_BUILDERS={}

def controller_flag(*flags,**kwargs):
    CONTROLLER_FLAGS.append((flags,kwargs))

def model_flag(*flags,**kwargs):
    MODEL_FLAGS.append((flags,kwargs))

def configure(kind,parser):
    for flags,options in (CONTROLLER_FLAGS if kind=="controller" else MODEL_FLAGS if kind=="model" else []):
        parser.add_argument(*flags,**options)

def identifier(name):
    if not isinstance(name,str) or not name.isascii() or not name.isidentifier() or keyword.iskeyword(name) or not name[0].isalpha() or len(name)>100:
        raise ValueError("Invalid generator identifier")
    return name

def table_name(name):
    stem=re.sub(r"(?<!^)(?=[A-Z])","_",name).lower()
    if stem.endswith(("s","x","z","ch","sh")):return stem+"es"
    if len(stem)>1 and stem.endswith("y") and stem[-2] not in "aeiou":return stem[:-1]+"ies"
    return stem+"s"

def write_plan(plan,root=None):
    """Preflight all destinations and roll back files and newly made directories.

    The project directory must be controlled by the caller. This is not a
    filesystem transaction or protection against concurrent hostile path swaps.
    """
    from .cli_generator_preview import preview_plan
    root=Path.cwd().resolve() if root is None else Path(root).resolve()
    report=preview_plan(plan,root=root,show_source=True)
    for row in report["files"]:
        status=row["status"]
        if status=="exists":raise FileExistsError(root/row["path"])
        if status!="ready":raise ValueError("Invalid generated destination: "+row["path"])
    created=[];directories=[]
    try:
        for row in report["files"]:
            target=root/row["path"]
            missing=[]
            parent=target.parent
            while parent!=root and not parent.exists():
                if parent.is_symlink():raise ValueError("Generated parent uses symlink")
                missing.append(parent);parent=parent.parent
            for parent in reversed(missing):
                try:parent.mkdir()
                except FileExistsError:
                    if parent.is_symlink() or not parent.is_dir():raise
                else:directories.append(parent)
            if any(p.is_symlink() for p in (target,*target.parents) if p!=root and p.is_relative_to(root)):
                raise ValueError("Generated path uses symlink")
            with target.open("xb") as stream:
                created.append(target)
                raw=row["source"].encode("utf-8")
                if stream.write(raw)!=len(raw):raise OSError("Incomplete generated file write")
    except BaseException as original:
        failures=[]
        for target in reversed(created):
            try:target.unlink(missing_ok=True)
            except OSError as error:failures.append(error)
        for parent in reversed(directories):
            try:parent.rmdir()
            except FileNotFoundError:pass
            except OSError as error:failures.append(error)
        if failures:raise BaseExceptionGroup("Generation failed; rollback incomplete",[original,*failures])
        raise
    return [target.relative_to(root) for target in created]


def controller_source(name,mode,model=None,requests=None):
    imports='from fastapi import HTTPException\n'
    if model:
        imports+=f'from fastapi import Depends\nfrom pyweb.bindings import model_binding\nfrom app.models.{model} import {model}\n'
    if requests:
        imports+=f"from app.requests.Store{requests}Request import Store{requests}Request\nfrom app.requests.Update{requests}Request import Update{requests}Request\n"
    methods=[]
    for action,parameters in MODES[mode]:
        if model and parameters=="id: int":parameters=f"resource: {model} = Depends(resolve)"
        if requests and action in ("store","update"):
            schema=("Store" if action=="store" else "Update")+requests+"Request"
            parameters=f"payload: {schema}"+(", "+parameters if parameters else "")
        args=", "+parameters if parameters else ""
        methods.append(f"    def {action}(self{args}):\n        raise HTTPException(501, \"Implement {action} before enabling this endpoint\")\n")
    body="class "+name+":\n"+"\n".join(methods)
    if model:
        body="def build_controller(db, *, current_user, scope):\n    resolve = model_binding(db, "+model+", 'id', current_user=current_user, scope=scope)\n"+ "\n".join("    "+line if line else "" for line in body.splitlines())+"\n    return "+name+"()\n"
    return imports+"\n"+body

def controller_plan(name,args):
    modes=[mode for mode in MODES if getattr(args,mode,False)]
    if len(modes)>1:raise ValueError("Choose one controller style")
    model=getattr(args,"model",None)
    if model:
        model=identifier(model)
        if modes and modes[0] not in ("resource","api"):raise ValueError("Model binding requires resource or API controller")
        if not modes:modes=["resource"]
    requests=getattr(args,"requests",False)
    routes=getattr(args,"routes",False)
    if (requests or routes) and not modes:modes=["resource"]
    if requests and modes[0] not in ("resource","api"):raise ValueError("Requests require resource or API controller")
    if not modes:return None
    entity=identifier(model or name.removesuffix("Controller") or name) if requests else None
    plan={f"app/controllers/{name}.py":controller_source(name,modes[0],model,entity)}
    if entity:plan.update(request_plan(entity))
    if routes:plan.update(controller_routes_plan(name,modes[0],model))
    return plan

def model_plan(name,args):
    selected=set(MODEL_BUILDERS)-{"frontend"} if getattr(args,"all",False) else {key for key in MODEL_BUILDERS if getattr(args,key,False)}
    resource=getattr(args,"resource",False)
    api=getattr(args,"api",False)
    if resource and api:raise ValueError("Choose resource or API controller")
    if getattr(args,"frontend",False):selected.update(("frontend","routes","migration"))
    if "routes" in selected:selected.update(("controller","requests"))
    if resource or api or "requests" in selected:selected.add("controller")
    if not selected:return None
    plan=model_source_plan(name)
    for key,builder in MODEL_BUILDERS.items():
        if key in selected:plan.update(builder(name,args))
    return plan

def generate_advanced(kind,args):
    if kind not in ("controller","model"):return None
    name=identifier(args.name)
    plan=controller_plan(name,args) if kind=="controller" else model_plan(name,args)
    return None if plan is None else write_plan(plan)

controller_flag("--resource","-r",action="store_true",help="Generate resource controller")
MODES["resource"]=(("index",""),("create",""),("store",""),("show","id: int"),("edit","id: int"),("update","id: int"),("destroy","id: int"))

controller_flag("--api",action="store_true",help="Generate API resource controller")
MODES["api"]=(("index",""),("store",""),("show","id: int"),("update","id: int"),("destroy","id: int"))

controller_flag("--invokable","-i",action="store_true",help="Generate single-action callable controller")
MODES["invokable"]=(("__call__",""),)

controller_flag("--singleton",action="store_true",help="Generate singleton controller without member identifier")
MODES["singleton"]=(("show",""),("edit",""),("update",""))

controller_flag("--model", "-m", metavar="MODEL",help="Bind member routes to a model through explicit authentication and scope")

def request_plan(entity):
    result={}
    for action in ("Store","Update"):
        name=action+entity+"Request"
        result[f"app/requests/{name}.py"]="from pydantic import BaseModel, ConfigDict, Field\n\nclass "+name+"(BaseModel):\n    model_config = ConfigDict(extra='forbid')\n    name: str = Field(min_length=1, max_length=255)\n"
    return result

controller_flag("--requests","-R",action="store_true",help="Generate store and update validation models")

def model_source_plan(name):
    table=table_name(name)
    return {f"app/models/{name}.py":f"from pyweb import Model\nfrom sqlalchemy.orm import Mapped, mapped_column\nfrom sqlalchemy import String\n\nclass {name}(Model):\n    __tablename__ = {table!r}\n    id: Mapped[int] = mapped_column(primary_key=True)\n    name: Mapped[str] = mapped_column(String(255), nullable=False)\n"}

def migration_plan(name,args):
    table=table_name(name)
    stamp=datetime.datetime.now(datetime.timezone.utc).strftime("%Y%m%d%H%M%S%f")
    return {f"database/migrations/{stamp}_create_{table}.py":f"import sqlalchemy as sa\n\ndef upgrade(op):\n    op.create_table({table!r}, sa.Column('id', sa.Integer, primary_key=True), sa.Column('name', sa.String(255), nullable=False))\n\ndef downgrade(op):\n    op.drop_table({table!r})\n"}

model_flag("--migration","-m",action="store_true",help="Generate matching reversible migration")
MODEL_BUILDERS["migration"]=migration_plan


def model_controller_plan(name,args):
    controller=name+"Controller"
    mode="api" if getattr(args,"api",False) else "resource"
    source=controller_source(controller,mode,name,name if getattr(args,"requests",False) or getattr(args,"all",False) or getattr(args,"routes",False) or getattr(args,"frontend",False) else None)
    return {f"app/controllers/{controller}.py":source}

model_flag("--controller","-c",action="store_true",help="Generate model-bound resource controller")
MODEL_BUILDERS["controller"]=model_controller_plan


def factory_plan(name,args):
    factory=name+"Factory"
    source=f"from app.models.{name} import {name}\n\nclass {factory}:\n    def make(self, *, name='Example'):\n        if not isinstance(name, str) or not 1 <= len(name.strip()) <= 255 or len(name) > 255:\n            raise ValueError('Invalid name')\n        return {name}(name=name)\n\n    def create(self, session, *, name='Example'):\n        model = self.make(name=name)\n        session.add(model)\n        session.flush()\n        return model\n"
    return {f"database/factories/{factory}.py":source}

model_flag("--factory","-f",action="store_true",help="Generate model factory")
MODEL_BUILDERS["factory"]=factory_plan


def seeder_plan(name,args):
    seeder=name+"Seeder"
    source=f"from app.models.{name} import {name}\n\ndef run(db, *, names=('Example',)):\n    if not isinstance(names, (list, tuple)) or len(names) > 1000 or any(not isinstance(value, str) or not value.strip() or len(value) > 255 for value in names):\n        raise ValueError('Invalid seed inventory')\n    with db.transaction() as session:\n        for value in names:\n            {name}.create(session, name=value)\n    return len(names)\n"
    return {f"database/seeders/{seeder}.py":source}

model_flag("--seed","--seeder","-s",dest="seed",action="store_true",help="Generate explicit model seeder")
MODEL_BUILDERS["seed"]=seeder_plan

def policy_plan(name,args):
    policy=name+"Policy"
    source="class "+policy+":\n"
    for action in ("view_any","view","create","update","delete","restore","force_delete"):
        source+=f"    def {action}(self, user, resource=None):\n        # Customize authorization explicitly.\n        return False\n\n"
    return {f"app/policies/{policy}.py":source}

model_flag("--policy",action="store_true",help="Generate deny-by-default authorization policy")
MODEL_BUILDERS["policy"]=policy_plan

def model_requests_plan(name,args):
    return request_plan(name)

model_flag("--all","-a",action="store_true",help="Generate model, migration, controller, factory, seeder, policy and requests")
MODEL_BUILDERS["requests"]=model_requests_plan

model_flag("--resource","-r",action="store_true",help="Generate resource controller")
model_flag("--api",action="store_true",help="Generate API controller")
model_flag("--requests","-R",action="store_true",help="Generate store and update request classes")

def controller_routes_plan(name,mode,model):
    entity=identifier(model or name.removesuffix("Controller") or name)
    path="/"+table_name(entity).replace("_","-")
    if mode in ("singleton","invokable"):path="/"+re.sub(r"(?<!^)(?=[A-Z])","-",entity).lower()
    if model:
        source=f"from app.controllers.{name} import build_controller\nfrom pyweb.generated_routes import register_controller\n\ndef register(router, *, db, current_user, scope):\n    controller = build_controller(db, current_user=current_user, scope=scope)\n    return register_controller(router, controller, path={path!r}, mode={mode!r}, current_user=current_user)\n"
    else:
        source=f"from app.controllers.{name} import {name}\nfrom pyweb.generated_routes import register_controller\n\ndef register(router, *, current_user):\n    return register_controller(router, {name}(), path={path!r}, mode={mode!r}, current_user=current_user)\n"
    return {f"routes/generated/{name}.py":source}

def model_routes_plan(name,args):
    # Frontend resources use the same /api namespace as the shared browser client.
    prefix="/api" if getattr(args,"frontend",False) else ""
    path=prefix+"/"+table_name(name).replace("_","-")
    source=f"from app.models.{name} import {name}\nfrom app.requests.Store{name}Request import Store{name}Request\nfrom app.requests.Update{name}Request import Update{name}Request\nfrom pyweb.generated_routes import crud_router\n\ndef register(router, *, db, current_user, scope, authorize, contract=None, relationships=None, collections=None, rich_fields=None, file_fields=None):\n    router.include_router(crud_router(db, {name}, Store{name}Request, Update{name}Request, path={path!r}, current_user=current_user, scope=scope, authorize=authorize, contract=contract, relationships=relationships, collections=collections, rich_fields=rich_fields, file_fields=file_fields))\n    return router\n"
    return {f"routes/generated/{name}.py":source}

controller_flag("--routes",action="store_true",help="Generate an explicit controller route registration module")
model_flag("--routes",action="store_true",help="Generate authenticated, scoped CRUD route registration module")
MODEL_BUILDERS["routes"]=model_routes_plan

model_flag("--frontend",action="store_true",help="Generate a reusable schema-driven frontend resource module, routes and migration")
def model_frontend_plan(name,args):
    from .cli_frontend_resource import frontend_resource_plan
    return frontend_resource_plan(name,table_name(name).replace("_","-"))
MODEL_BUILDERS["frontend"]=model_frontend_plan

def run_seeder(db,name,root=None):
    """Invoke an explicitly named project seeder without importing arbitrary paths."""
    from importlib.util import spec_from_file_location,module_from_spec
    name=identifier(name)
    root=Path.cwd() if root is None else Path(root).resolve()
    path=root/"database/seeders"/(name+".py")
    if not path.is_file() or not path.resolve().is_relative_to(root) or any(p.is_symlink() for p in (path,*path.parents) if p!=root and p.is_relative_to(root)):
        raise ValueError("Generated seeder not found")
    spec=spec_from_file_location("_pyweb_seeder_"+name,path)
    module=module_from_spec(spec)
    spec.loader.exec_module(module)
    if not callable(getattr(module,"run",None)):raise ValueError("Seeder must define run(db)")
    return module.run(db)
