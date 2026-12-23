"""Interactive project setup with descriptive choices and explicit confirmation."""
import re
from .cli_presentation import color_enabled, paint
from .prompts import PromptUnavailable

FRONTEND_LABELS={
    "api":"API only — backend endpoints",
    "html":"HTML — server-rendered templates",
    "react":"React — JavaScript frontend",
    "vue":"Vue — progressive frontend",
    "svelte":"Svelte — compiled frontend",
    "vanilla":"Vanilla JavaScript — minimal frontend",
    "angular":"Angular — TypeScript frontend",
    "next":"Next.js — React framework",
    "nuxt":"Nuxt — Vue framework",
    "spring-boot":"Spring Boot — Java backend integration",
}

def professional_wizard(prompts, create, frontends, *, color_mode=None):
    if not prompts.interactive:
        raise PromptUnavailable("Interactive input required; use pyweb new for unattended creation")
    color=color_enabled(prompts.output,color_mode)
    def write(value):
        prompts.output.write(value+"\n")
        prompts.output.flush()
    def heading(value):
        write(paint(value,"1;33",color))
    write(paint("MSS PayWeb · Project setup","1;32",color))
    heading("Step 1 of 3 · Project name")
    name=prompts.text("Project name",validate=lambda value:re.fullmatch(r"[A-Za-z][A-Za-z0-9_-]*",value) is not None)
    heading("Step 2 of 3 · Frontend starter")
    frontend=prompts.select("Frontend",{kind:FRONTEND_LABELS.get(kind,kind) for kind in frontends},default="html")
    install=False
    if frontend not in ("api","html","spring-boot"):
        install=prompts.confirm("Install npm dependencies now",default=False)
    heading("Step 3 of 3 · Review")
    write("  Project: "+name)
    write("  Frontend: "+frontend)
    write("  Install npm dependencies: "+("Yes" if install else "No"))
    if not prompts.confirm("Create project",default=False):
        return None
    return create(name,frontend,install)

def project_name(value):
    if not isinstance(value,str) or not re.fullmatch(r"[A-Za-z][A-Za-z0-9_-]{0,127}",value): raise ValueError("invalid project name")
    return value

def project_frontends(frontends):
    from itertools import islice
    if isinstance(frontends,(str,bytes)): raise ValueError("invalid starters")
    rows=tuple(islice(frontends,101))
    if not rows or len(rows)>100 or any(not isinstance(v,str) or not re.fullmatch(r"[a-z][a-z0-9-]{0,63}",v) for v in rows) or len(set(rows))!=len(rows): raise ValueError("invalid starters")
    return rows

def project_frontend_choices(frontends):
    return {kind:FRONTEND_LABELS.get(kind,kind) for kind in project_frontends(frontends)}

def project_frontend(value,frontends):
    if value not in project_frontends(frontends): raise ValueError("unknown starter")
    return value

def project_requires_npm(frontend):
    return frontend not in ("api","html","spring-boot")

def project_plan(name,frontend,frontends,*,install=False):
    name=project_name(name)
    frontend=project_frontend(frontend,frontends)
    if type(install) is not bool or install and not project_requires_npm(frontend): raise ValueError("invalid install policy")
    return {"name":name,"frontend":frontend,"install":install}

def project_validate_plan(plan,frontends):
    if not isinstance(plan,dict) or set(plan)!={"name","frontend","install"}: raise ValueError("invalid plan")
    return project_plan(plan["name"],plan["frontend"],frontends,install=plan["install"])

def project_plan_review(plan,frontends):
    row=project_validate_plan(plan,frontends)
    return (f"Project: {row['name']}",f"Frontend: {row['frontend']}","Install npm dependencies: "+("Yes" if row["install"] else "No"))

def project_plan_digest(plan,frontends):
    import json,hashlib
    return hashlib.sha256(json.dumps(project_validate_plan(plan,frontends),sort_keys=True,separators=(",",":")).encode()).hexdigest()

def project_execute_plan(plan,frontends,create,*,confirmed=False):
    row=project_validate_plan(plan,frontends)
    if type(confirmed) is not bool: raise ValueError("invalid confirmation")
    if not confirmed: return None
    if not callable(create): raise TypeError("create must be callable")
    return create(row["name"],row["frontend"],row["install"])
