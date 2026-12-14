"""Generate reviewed service units without installing or starting them."""
from .forge import Site
def services(site,*,workers=1,scheduler=False):
    if not isinstance(site,Site) or type(workers) is not int or not 1<=workers<=16 or type(scheduler) is not bool:raise ValueError("Invalid service configuration")
    def unit(name,command):
        return f"""[Unit]
Description=PyWeb {site.name} {name}
After=network-online.target
Wants=network-online.target

[Service]
Type=simple
User={site.user}
WorkingDirectory={site.root}
EnvironmentFile={site.root}/.env
Environment=APP_ENV=production APP_DEBUG=false
ExecStart={site.root}/.venv/bin/pyweb {command}
Restart=on-failure
RestartSec=5
TimeoutStopSec=90
NoNewPrivileges=true
PrivateTmp=true
ProtectSystem=full
UMask=0077

[Install]
WantedBy=multi-user.target
"""
    result={f"{site.name}-worker-{n}.service":unit(f"worker {n}","queue:work") for n in range(1,workers+1)}
    if scheduler:result[f"{site.name}-scheduler.service"]=unit("scheduler","schedule:work")
    return result
