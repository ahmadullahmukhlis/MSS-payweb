"""Generate reviewed service units without installing or starting them."""
from .forge import Site
def services(site,*,workers=1,scheduler=False,restart_seconds=5,stop_seconds=90,memory_mb=None,cpu_percent=None,tasks_max=None):
    if not isinstance(site,Site) or type(workers) is not int or not 1<=workers<=16 or type(scheduler) is not bool:raise ValueError("Invalid service configuration")
    if type(restart_seconds) is not int or not 1<=restart_seconds<=300 or type(stop_seconds) is not int or not 1<=stop_seconds<=3600:raise ValueError('Invalid service timing')
    resource_lines=_resource_policy(memory_mb,cpu_percent,tasks_max)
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
RestartSec={restart_seconds}
TimeoutStopSec={stop_seconds}
NoNewPrivileges=true
PrivateTmp=true
ProtectSystem=full
UMask=0077
{resource_lines}
[Install]
WantedBy=multi-user.target
"""
    result={f"{site.name}-worker-{n}.service":unit(f"worker {n}","queue:work") for n in range(1,workers+1)}
    if scheduler:result[f"{site.name}-scheduler.service"]=unit("scheduler","schedule:work")
    return result

def _resource_policy(memory_mb,cpu_percent,tasks_max):
    lines=[]
    for name,value,minimum,maximum,suffix in (('MemoryMax',memory_mb,64,65536,'M'),('CPUQuota',cpu_percent,1,3200,'%'),('TasksMax',tasks_max,1,65536,'')):
        if value is None:continue
        if type(value) is not int or not minimum<=value<=maximum:raise ValueError('Invalid worker resource limit')
        lines.append(f'{name}={value}{suffix}')
    return '\n'.join(lines)+'\n' if lines else ''

def worker_service_policy(*,workers=1,scheduler=False,restart_seconds=5,stop_seconds=90,memory_mb=None,cpu_percent=None,tasks_max=None):
    if type(workers) is not int or not 1<=workers<=16 or type(scheduler) is not bool:raise ValueError('Invalid worker policy')
    if type(restart_seconds) is not int or not 1<=restart_seconds<=300 or type(stop_seconds) is not int or not 1<=stop_seconds<=3600:raise ValueError('Invalid service timing')
    _resource_policy(memory_mb,cpu_percent,tasks_max)
    return {**{k:v for k,v in (('memory_mb',memory_mb),('cpu_percent',cpu_percent),('tasks_max',tasks_max)) if v is not None},'workers':workers,'scheduler':scheduler,**({'restart_seconds':restart_seconds} if restart_seconds!=5 else {}),**({'stop_seconds':stop_seconds} if stop_seconds!=90 else {})}

def worker_unit_names(site,**options):
    return tuple(services(site,**worker_service_policy(**options)))

def worker_unit_inventory(site,**options):
    import hashlib
    return {k:{'bytes':len(v.encode()),'sha256':hashlib.sha256(v.encode()).hexdigest()} for k,v in services(site,**worker_service_policy(**options)).items()}

def worker_unit_plan_digest(site,**options):
    import hashlib,json
    return hashlib.sha256(json.dumps(worker_unit_inventory(site,**options),sort_keys=True,separators=(',',':')).encode()).hexdigest()

def worker_unit_plan_diff(site,before,after):
    a,b=(worker_unit_inventory(site,**v) for v in (before,after))
    return {'added':tuple(sorted(b.keys()-a.keys())),'removed':tuple(sorted(a.keys()-b.keys())),'changed':tuple(sorted(k for k in a.keys()&b.keys() if a[k]!=b[k]))}

def worker_unit_select(site,names,**options):
    rows=services(site,**worker_service_policy(**options))
    if not isinstance(names,(tuple,list)) or not names or len(names)>len(rows) or any(not isinstance(n,str) for n in names) or len(set(names))!=len(names) or not set(names)<=rows.keys():raise ValueError('Invalid service selection')
    return {k:rows[k] for k in names}

def worker_unit_require_digest(site,expected,**options):
    import hmac
    import re
    if not isinstance(expected,str) or not re.fullmatch(r'[a-f0-9]{64}',expected):raise ValueError('Invalid service plan digest')
    if not hmac.compare_digest(worker_unit_plan_digest(site,**options),expected):raise ValueError('Service plan changed')
    return services(site,**worker_service_policy(**options))

def worker_unit_report(site,**options):
    rows=worker_unit_inventory(site,**options)
    return {'units':tuple(rows),'bytes':sum(r['bytes'] for r in rows.values()),'digest':worker_unit_plan_digest(site,**options)}

def worker_unit_require_budget(site,maximum,**options):
    if type(maximum) is not int or not 1<=maximum<=17:raise ValueError('Invalid service budget')
    rows=worker_unit_names(site,**options)
    if len(rows)>maximum:raise ValueError('Service budget exceeded')
    return rows

def worker_unit_compare_installed(site,installed,**options):
    import hashlib
    rows=worker_unit_inventory(site,**options)
    if not isinstance(installed,dict) or len(installed)>100 or any(not isinstance(k,str) or not isinstance(v,str) for k,v in installed.items()):raise ValueError('Invalid installed unit inventory')
    if any(len(k)>255 or len(v.encode('utf-8'))>262144 for k,v in installed.items()) or sum(len(v.encode('utf-8')) for v in installed.values())>1048576:raise ValueError('Installed unit inventory exceeds budget')
    return {'missing':tuple(k for k in rows if k not in installed),'changed':tuple(k for k in rows if k in installed and hashlib.sha256(installed[k].encode()).hexdigest()!=rows[k]['sha256']),'matching':tuple(k for k in rows if k in installed and hashlib.sha256(installed[k].encode()).hexdigest()==rows[k]['sha256'])}
