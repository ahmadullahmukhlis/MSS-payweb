from .core import ServiceProvider
class ProductionDebugGuard(ServiceProvider):
    def boot(self,app):
        if app.debug is not False or app.settings.debug is not False:raise RuntimeError("Production requires debug mode disabled")

def parse_debug_flag(value):
    if not isinstance(value,str) or value not in ("true","false","1","0"):raise ValueError("Invalid debug flag")
    return value in ("true","1")

def environment_debug(environ,*,name="APP_DEBUG"):
    import re
    if not isinstance(name,str) or not re.fullmatch(r"[A-Z_][A-Z0-9_]*",name):raise ValueError("Invalid variable name")
    if name not in environ:raise ValueError("Explicit debug setting required")
    return parse_debug_flag(environ[name])

def debug_snapshot(app):
    values={"application":app.debug,"settings":app.settings.debug}
    if any(type(v) is not bool for v in values.values()):raise ValueError("Invalid debug configuration")
    return values

def debug_conflicts(app,environ,*,name="APP_DEBUG"):
    flags=debug_snapshot(app);flags["environment"]=environment_debug(environ,name=name)
    return tuple(k for k,v in flags.items() if v!=flags["environment"])

def production_report(app,environ,*,name="APP_DEBUG"):
    flags=debug_snapshot(app);flags["environment"]=environment_debug(environ,name=name)
    return {"enabled":tuple(k for k,v in flags.items() if v),"consistent":len(set(flags.values()))==1,"ready":not any(flags.values())}

def require_production(app,environ,*,name="APP_DEBUG"):
    report=production_report(app,environ,name=name)
    if not report["ready"]:raise RuntimeError("Production debug policy failed")
    return report

def debug_changes(previous,current):
    a,b=map(debug_snapshot,(previous,current))
    return tuple(k for k in a if a[k]!=b[k])

def require_matching_flags(app):
    flags=debug_snapshot(app)
    if flags["application"]!=flags["settings"]:raise RuntimeError("Debug settings conflict")
    return flags["application"]

class ExplicitProductionDebugGuard(ProductionDebugGuard):
    def __init__(self,environ,*,name="APP_DEBUG"):
        environment_debug(environ,name=name);self.environ=environ;self.name=name
    def boot(self,app):
        super().boot(app)
        require_production(app,self.environ,name=self.name)

def fleet_debug_report(targets):
    if not isinstance(targets,dict) or not 1<=len(targets)<=50 or any(not isinstance(k,str) or not k for k in targets):raise ValueError("Invalid targets")
    reports={name:production_report(app,environ) for name,(app,environ) in targets.items()}
    return {"ready":all(r["ready"] for r in reports.values()),"targets":reports}
