"""Render reviewed Linux deployment configuration without privileged host changes."""
from dataclasses import dataclass
import re
from pathlib import PurePosixPath

def _path(value):
    if not isinstance(value,str) or not re.fullmatch(r"/[A-Za-z0-9_./-]{1,240}",value) or ".." in PurePosixPath(value).parts:
        raise ValueError("Invalid deployment path")
    return str(PurePosixPath(value))

@dataclass(frozen=True)
class Site:
    name:str
    domain:str
    root:str
    user:str
    port:int=8000
    workers:int=2
    def __post_init__(self):
        if not isinstance(self.name,str) or not re.fullmatch(r"[a-z][a-z0-9-]{0,39}",self.name):raise ValueError("Invalid service name")
        if not isinstance(self.user,str) or not re.fullmatch(r"[a-z_][a-z0-9_-]{0,30}",self.user) or self.user=="root":raise ValueError("Use an unprivileged account")
        if not isinstance(self.domain,str) or len(self.domain)>253 or not re.fullmatch(r"(?:[a-z0-9](?:[a-z0-9-]{0,61}[a-z0-9])?\.)+[a-z0-9](?:[a-z0-9-]{0,61}[a-z0-9])?",self.domain):raise ValueError("Invalid DNS hostname")
        if type(self.port) is not int or not 1024<=self.port<=65535 or type(self.workers) is not int or not 1<=self.workers<=32:raise ValueError("Invalid worker or port")
        if _path(self.root)!=self.root or self.root.startswith('//'):raise ValueError("Use a normalized absolute deployment root")

    def systemd(self):
        return f"""[Unit]
Description=PyWeb {self.name}
After=network-online.target
Wants=network-online.target

[Service]
Type=simple
User={self.user}
WorkingDirectory={self.root}
EnvironmentFile={self.root}/.env
Environment=APP_ENV=production APP_DEBUG=false
ExecStart={self.root}/.venv/bin/uvicorn main:app --host 127.0.0.1 --port {self.port} --workers {self.workers} --proxy-headers --forwarded-allow-ips 127.0.0.1
Restart=on-failure
RestartSec=5
NoNewPrivileges=true
PrivateTmp=true
ProtectSystem=full
UMask=0077

[Install]
WantedBy=multi-user.target
"""

    def caddy(self):
        return f"""{self.domain} {{
    reverse_proxy 127.0.0.1:{self.port}
}}
"""

    def with_workers(self,workers):
        from dataclasses import replace
        return replace(self,workers=workers)

    def with_port(self,port):
        from dataclasses import replace
        return replace(self,port=port)

    def with_domain(self,domain):
        from dataclasses import replace
        return replace(self,domain=domain)

    def with_root(self,root):
        from dataclasses import replace
        return replace(self,root=root)

    def service_name(self):
        return self.name+'.service'

    def local_origin(self):
        return f'http://127.0.0.1:{self.port}'

    def files(self):
        return {self.service_name():self.systemd(),self.name+'.caddy':self.caddy()}

    def config_digests(self):
        import hashlib
        return {k:hashlib.sha256(v.encode()).hexdigest() for k,v in self.files().items()}

    def configuration_diff(self,other):
        if not isinstance(other,Site):raise TypeError('Expected site')
        old,new=self.files(),other.files()
        return {'added':tuple(sorted(new.keys()-old.keys())),'removed':tuple(sorted(old.keys()-new.keys())),'changed':tuple(k for k in sorted(old.keys()&new.keys()) if old[k]!=new[k])}

    def with_user(self,user):
        from dataclasses import replace
        return replace(self,user=user)

    def with_name(self,name):
        from dataclasses import replace
        return replace(self,name=name)

    def configuration_matches(self,expected):
        return isinstance(expected,dict) and expected==self.config_digests()

    def verify_config(self,expected):
        if not self.configuration_matches(expected):raise ValueError('Configuration changed')
        return True
