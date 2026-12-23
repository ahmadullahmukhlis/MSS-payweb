"""Explicit local project inventory and foreground development process runner."""
from pathlib import Path
import json,os,re,subprocess,sys
from dataclasses import dataclass

@dataclass(frozen=True)
class Project:
    name:str
    root:Path
    port:int
    def __post_init__(self):
        if not isinstance(self.name,str) or not re.fullmatch(r"[a-z][a-z0-9_-]{0,63}",self.name):raise ValueError("Invalid project name")
        root=Path(self.root).resolve(strict=True)
        if not root.is_dir() or not (root/"main.py").is_file() or (root/"main.py").is_symlink():raise ValueError("Expected trusted project main.py")
        if type(self.port) is not int or not 1024<=self.port<=65535:raise ValueError("Invalid development port")
        object.__setattr__(self,"root",root)

class Workspaces:
    def __init__(self,projects):
        self.projects={}
        ports=set()
        for p in projects:
            if not isinstance(p,Project) or p.name in self.projects or p.port in ports or len(self.projects)>=100:raise ValueError("Invalid or duplicate project")
            self.projects[p.name]=p;ports.add(p.port)

    def save(self,path):
        path=Path(path)
        fd=os.open(path,os.O_CREAT|os.O_EXCL|os.O_WRONLY,0o600)
        with os.fdopen(fd,"w",encoding="utf-8") as out:
            json.dump([{"name":p.name,"root":str(p.root),"port":p.port} for p in self.projects.values()],out,indent=2)
        return path

    @classmethod
    def load(cls,path):
        path=Path(path)
        if path.is_symlink() or not path.is_file():raise ValueError("Trusted registry required")
        with path.open("rb") as stream:raw=stream.read(65537)
        if len(raw)>65536:raise ValueError("Registry too large")
        data=json.loads(raw)
        if not isinstance(data,list) or len(data)>100 or any(not isinstance(p,dict) or set(p)!={"name","root","port"} for p in data):raise ValueError("Invalid registry")
        return cls(Project(**p) for p in data)

    def command(self,name):
        p=self.projects[name]
        return [sys.executable,"-m","uvicorn","main:app","--host","127.0.0.1","--port",str(p.port),"--reload"]

    def run(self,name,*,runner=subprocess.run):
        p=self.projects[name]
        return runner(self.command(name),cwd=p.root,shell=False,check=False).returncode

    def names(self):
        return tuple(self.projects)

    def get(self,name):
        return self.projects[name]

    def by_port(self,port):
        if type(port) is not int or not 1024<=port<=65535:raise ValueError('Invalid port')
        return next((p for p in self.projects.values() if p.port==port),None)

    def with_project(self,project):
        return Workspaces([*self.projects.values(),project])

    def without_project(self,name):
        if name not in self.projects:raise KeyError(name)
        return Workspaces(p for k,p in self.projects.items() if k!=name)

    def with_port(self,name,port):
        from dataclasses import replace
        if name not in self.projects:raise KeyError(name)
        return Workspaces(replace(p,port=port) if k==name else p for k,p in self.projects.items())

    def available_port(self,start=8000,*,end=9000):
        if type(start) is not int or type(end) is not int or not 1024<=start<=end<=65535:raise ValueError('Invalid port interval')
        used={p.port for p in self.projects.values()}
        return next((port for port in range(start,end+1) if port not in used),None)

    def inventory(self):
        return tuple({'name':p.name,'root':str(p.root),'port':p.port} for p in self.projects.values())

    def commands(self,names):
        if not isinstance(names,(list,tuple)) or not names or len(names)>100 or len(set(names))!=len(names):raise ValueError('Invalid workspace selection')
        return {name:self.command(name) for name in names}

    def with_name(self,name,new_name):
        from dataclasses import replace
        if name not in self.projects:raise KeyError(name)
        return Workspaces(replace(p,name=new_name) if k==name else p for k,p in self.projects.items())
