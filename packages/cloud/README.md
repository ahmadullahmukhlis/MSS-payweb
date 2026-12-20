# MSS PyWeb Cloud

Independent local deployment configuration package inspired by Laravel Cloud. Generates Kubernetes Deployments, private Services, optional HPAs and PodDisruptionBudgets. Container images must use immutable digests. Secrets are referenced by name; no secret values are generated. Review the manifests and configure cluster security, ingress, TLS, resource requirements and database access before applying. This does not include a hosted platform or automatically deploy anything.

```python
from mss_pyweb_cloud import Workload, write_workload
workload = Workload("shop", "registry.example/shop@sha256:" + "a"*64, "shop-secrets")
write_workload(workload, "workload.json", scaling={"minimum":2,"maximum":5})
```
Build with python -m build packages/cloud and install alongside the matching core wheel. Not yet published to PyPI.
