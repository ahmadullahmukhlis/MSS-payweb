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

def environment_names(environments):
    if not isinstance(environments,Environments):raise TypeError('Environments required')
    return tuple(environments.projects)

def environment_ready(environments,name):
    if name not in environment_names(environments):raise KeyError(name)
    try:environments.interpreter(name)
    except ValueError:return False
    return True

def environment_inventory(environments):
    return {name:{'ready':environment_ready(environments,name),'port':environments.projects[name].port} for name in environment_names(environments)}

def environment_require_ready(environments,names):
    if not isinstance(names,(tuple,list)) or not names or len(names)>100 or len(set(names))!=len(names):raise ValueError('Invalid project selection')
    if any(not environment_ready(environments,n) for n in names):raise RuntimeError('Virtual environment unavailable')
    return tuple(names)

def environment_test_selectors(selectors):
    import re
    if not isinstance(selectors,(list,tuple)) or len(selectors)>100:raise ValueError('Invalid test selection')
    for value in selectors:
        if not isinstance(value,str) or len(value)>512 or not re.fullmatch(r'tests(?:/[A-Za-z0-9_.-]+)*(?:::[A-Za-z_][A-Za-z0-9_]*)*',value) or any(p in ('.','..') for p in value.split('::',1)[0].split('/')):raise ValueError('Invalid test selector')
    return tuple(selectors)

def environment_test_command(environments,name,selectors=(),*,fail_fast=False):
    if type(fail_fast) is not bool:raise ValueError('Invalid fail-fast policy')
    environment_require_ready(environments,[name]);rows=environment_test_selectors(selectors)
    return [str(environments.interpreter(name)),'-m','pytest',*(['-x'] if fail_fast else []),*rows]

def environment_test_selected(environments,name,selectors=(),*,fail_fast=False,timeout=300,runner=subprocess.run):
    if type(timeout) is not int or not 1<=timeout<=3600 or not callable(runner):raise ValueError('Invalid test execution policy')
    command=environment_test_command(environments,name,selectors,fail_fast=fail_fast)
    return runner(command,cwd=environments.projects[name].root,shell=False,check=False,timeout=timeout).returncode

def environment_test_batch(environments,names,*,timeout=300,runner=subprocess.run):
    rows=environment_require_ready(environments,names)
    return {n:environment_test_selected(environments,n,timeout=timeout,runner=runner) for n in rows}

def environment_test_report(results):
    if not isinstance(results,dict) or any(not isinstance(k,str) or type(v) is not int for k,v in results.items()):raise ValueError('Invalid test results')
    return {'passed':tuple(k for k,v in results.items() if v==0),'failed':tuple(k for k,v in results.items() if v!=0),'total':len(results)}

def environment_require_tests(results):
    report=environment_test_report(results)
    if not report['total'] or report['failed']:raise RuntimeError('Project tests failed')
    return report
