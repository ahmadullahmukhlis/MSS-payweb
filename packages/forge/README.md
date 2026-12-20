# MSS PyWeb Forge

Standalone local Linux deployment configuration generator inspired by Laravel Forge. Produces reviewable systemd web/queue/scheduler units and a Caddy reverse-proxy configuration. Services use an unprivileged user and reference an application-owned .env file. No root commands, provisioning, SSH, service installation, firewall changes or cloud accounts are involved.

```python
from mss_pyweb_forge import Site, configuration_bundle
site = Site("shop", "shop.example.org", "/srv/shop", "deploy")
config = configuration_bundle(site, queue_workers=2, scheduler=True)
```
Review all configuration before installing it through your own deployment workflow. Build with python -m build packages/forge; install with matching core wheel. Not yet published to PyPI.
