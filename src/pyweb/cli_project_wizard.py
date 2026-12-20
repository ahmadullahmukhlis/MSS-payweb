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
