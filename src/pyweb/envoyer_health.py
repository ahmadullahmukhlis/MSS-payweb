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
