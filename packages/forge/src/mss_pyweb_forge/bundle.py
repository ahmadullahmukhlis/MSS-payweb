"""Compose deployment configuration for operator review without host changes."""
from pyweb.forge import Site
from pyweb.forge_workers import services

def configuration_bundle(site,*,queue_workers=0,scheduler=False):
    if not isinstance(site,Site) or type(queue_workers) is not int or not 0<=queue_workers<=16 or type(scheduler) is not bool:
        raise ValueError("Invalid deployment bundle")
    result={f"{site.name}.service":site.systemd(),"Caddyfile":site.caddy()}
    if queue_workers or scheduler:
        extra=services(site,workers=max(1,queue_workers),scheduler=scheduler)
        if queue_workers==0:
            extra.pop(f"{site.name}-worker-1.service")
        result.update(extra)
    return result
