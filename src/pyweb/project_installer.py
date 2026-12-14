"""Install scaffold projects into a caller-selected trusted directory."""
from pathlib import Path
import shutil
from .scaffold import BASE,FRONTENDS,frontend
from .installer_project_directory_guard import prepare_project_directory
from .security import Encryption

def install(parent,name,*,kind="html",install_frontend=False):
    if kind not in FRONTENDS or type(install_frontend) is not bool:
        raise ValueError("Invalid frontend selection")
    root=prepare_project_directory(parent,name)
    try:
        for relative,template in BASE.items():
            path=root/relative
            if not path.resolve().is_relative_to(root): raise ValueError("Template path escapes project")
            path.parent.mkdir(parents=True,exist_ok=True)
            with path.open("x",encoding="utf-8") as stream:
                stream.write(template.replace("{project}",name.lower().replace("_","-")))
        environment=root/".env"
        import os
        fd=os.open(environment,os.O_WRONLY|os.O_CREAT|os.O_EXCL,0o600)
        with os.fdopen(fd,"w",encoding="utf-8") as stream:
            stream.write(BASE[".env.example"].replace("APP_KEY=\n","APP_KEY="+Encryption.key()+"\n"))
        frontend(root,kind,install_frontend)
        return root
    except BaseException:
        # Only remove the newly created project; never a pre-existing project.
        shutil.rmtree(root)
        raise
