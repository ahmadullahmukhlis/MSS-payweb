"""Coordinated local release activation with explicit service and health callbacks."""
import os,secrets
from pathlib import Path
from .envoyer import Releases
def _switch(releases,name):
    temporary=releases.root/(".current-"+secrets.token_hex(12))
    try:
        temporary.symlink_to(Path("releases")/name,target_is_directory=True)
        os.replace(temporary,releases.current)
    finally:
        if temporary.is_symlink():temporary.unlink()
def deploy(releases,name,*,prepare,restart,healthy):
    if not isinstance(releases,Releases) or not all(callable(cb) for cb in (prepare,restart,healthy)):raise TypeError("Explicit deployment callbacks required")
    with releases._lock():
        target=releases.target(name);previous=releases.active()
        if previous is None:raise ValueError("A known rollback release is required")
        if name==previous:raise ValueError("Release already active")
        if prepare(target) is not True:raise RuntimeError("Release preparation failed")
        _switch(releases,name)
        try:
            if restart(target) is not True or healthy(target) is not True:raise RuntimeError("New release unhealthy")
        except Exception:
            try:
                prior=releases.target(previous);_switch(releases,previous)
                if restart(prior) is not True or healthy(prior) is not True:raise RuntimeError("Rollback unhealthy")
            except Exception:raise RuntimeError("Deployment and rollback failed; operator intervention required") from None
            raise RuntimeError("Deployment failed; previous release restored") from None
        return {"active":name,"previous":previous}

from .orm_tools import sync_call

def deployment_callbacks(callbacks):
    if not isinstance(callbacks,(list,tuple)) or not 1<=len(callbacks)<=16 or any(not callable(v) for v in callbacks): raise ValueError("Invalid deployment checks")
    return tuple(callbacks)

def all_release_checks(*checks):
    checks=deployment_callbacks(checks)
    return lambda target:all(sync_call(check,target) is True for check in checks)

def release_file_check(required):
    if not isinstance(required,(list,tuple)) or not 1<=len(required)<=100 or any(not isinstance(v,str) or not v or Path(v).is_absolute() or ".." in Path(v).parts or "\\" in v for v in required): raise ValueError("Invalid release file list")
    required=tuple(required)
    if len(set(required))!=len(required):raise ValueError('Duplicate release file')
    def check(target):
        target=Path(target).resolve(strict=True)
        for name in required:
            path=target/name
            if any((target.joinpath(*Path(name).parts[:i])).is_symlink() for i in range(1,len(Path(name).parts)+1)):return False
            if not path.is_file() or path.is_symlink() or target not in path.resolve().parents: return False
        return True
    return check

def deployment_preview(releases,name,*,check):
    if not isinstance(releases,Releases) or not callable(check): raise TypeError("Release check required")
    with releases._lock():
        target=releases.target(name);previous=releases.active()
        return {"target":name,"previous":previous,"ready":previous is not None and previous!=name and sync_call(check,target) is True}

def deployment_plan_digest(plan):
    import hashlib,json
    if not isinstance(plan,dict) or set(plan)!={"target","previous","ready"} or not isinstance(plan["target"],str) or (plan["previous"] is not None and not isinstance(plan["previous"],str)) or type(plan["ready"]) is not bool: raise ValueError("Invalid deployment plan")
    return hashlib.sha256(json.dumps(plan,sort_keys=True,separators=(",",":")).encode()).hexdigest()

def deployment_review(releases,name,*,check):
    plan=deployment_preview(releases,name,check=check)
    return {"plan":plan,"digest":deployment_plan_digest(plan)}

def deploy_if_current(releases,name,*,expected,prepare,restart,healthy):
    if not isinstance(releases,Releases) or not all(callable(cb) for cb in (prepare,restart,healthy)): raise TypeError("Explicit deployment callbacks required")
    with releases._lock():
        target=releases.target(name);previous=releases.active()
        if previous is None or previous!=expected or previous==name: raise RuntimeError("Active release changed")
        if sync_call(prepare,target) is not True: raise RuntimeError("Release preparation failed")
        _switch(releases,name)
        try:
            if sync_call(restart,target) is not True or sync_call(healthy,target) is not True: raise RuntimeError("New release unhealthy")
        except Exception:
            try:
                prior=releases.target(previous);_switch(releases,previous)
                if sync_call(restart,prior) is not True or sync_call(healthy,prior) is not True: raise RuntimeError("Rollback unhealthy")
            except Exception: raise RuntimeError("Deployment and rollback failed; operator intervention required") from None
            raise RuntimeError("Deployment failed; previous release restored") from None
        return {"active":name,"previous":previous}

def deploy_reviewed(releases,plan,*,digest,prepare,restart,healthy):
    import hmac
    if not isinstance(digest,str) or not digest.isascii() or not hmac.compare_digest(deployment_plan_digest(plan),digest) or plan["ready"] is not True: raise ValueError("Deployment plan not ready")
    return deploy_if_current(releases,plan["target"],expected=plan["previous"],prepare=prepare,restart=restart,healthy=healthy)

def deployment_health_gate(releases,name,checks):
    if not isinstance(releases,Releases): raise TypeError("Release inventory required")
    target=releases.target(name);return all_release_checks(*deployment_callbacks(checks))(target)

def deployment_chain(releases,name,*,expected,prepare_checks,restart,health_checks):
    return deploy_if_current(releases,name,expected=expected,prepare=all_release_checks(*deployment_callbacks(prepare_checks)),restart=restart,healthy=all_release_checks(*deployment_callbacks(health_checks)))
