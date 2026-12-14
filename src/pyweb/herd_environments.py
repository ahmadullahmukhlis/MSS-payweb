"""Explicit trusted project virtualenv execution, without global package installation."""
import os
import subprocess
import sys
from .herd import Project,Workspaces

class Environments(Workspaces):
    def interpreter(self,name):
        project=self.projects[name]
        folder=project.root/".venv"
        marker=folder/"pyvenv.cfg"
        executable=folder/("Scripts/python.exe" if os.name=="nt" else "bin/python")
        if folder.is_symlink() or not folder.is_dir() or marker.is_symlink() or not marker.is_file() or not executable.is_file():
            raise ValueError("Initialize a trusted project virtual environment")
        # Do not resolve the interpreter symlink: Python needs its virtualenv path.
        return executable
    def initialize(self,name,*,runner=subprocess.run):
        project=self.projects[name]
        folder=project.root/".venv"
        if folder.exists() or folder.is_symlink():raise FileExistsError("Review existing virtual environment")
        result=runner([sys.executable,"-m","venv",str(folder)],cwd=project.root,shell=False,check=False,timeout=120)
        if result.returncode!=0:raise RuntimeError("Virtual environment creation failed; review partial directory")
        return self.interpreter(name)
    def command(self,name):
        p=self.projects[name]
        return [str(self.interpreter(name)),"-m","uvicorn","main:app","--host","127.0.0.1","--port",str(p.port),"--reload"]
    def test(self,name,*,runner=subprocess.run):
        p=self.projects[name]
        return runner([str(self.interpreter(name)),"-m","pytest"],cwd=p.root,shell=False,check=False).returncode
