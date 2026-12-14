# MSS PyWeb Pennant

Install the matching core wheel and this companion wheel, built with
`python -m build packages/pennant`. This is not published to PyPI.

Run the framework's tracked migrations first. Define features with explicit
eligibility and rollout rules, then protect server routes using an authenticated
application-provided context resolver:

```python
from fastapi import Depends
from mss_pyweb_pennant import Feature, Features, FeatureContext, require_feature

flags = Features(db, {"reports": Feature(10000, lambda user: user.is_paid)})

def context(user=Depends(authenticated_user)):
    return FeatureContext(subject=str(user.id), principal=user)

@router.get("/reports", dependencies=[Depends(require_feature(flags, "reports", context))])
def reports():
    return {"available": True}
```

Disabled features return 404; authentication errors from the resolver are
preserved. Do not accept unverified subject IDs from client requests. Continue
to enforce resource authorization independently. Existing persistent assignment
overrides are shared across rollout namespaces; namespace changes affect
bucketing only. The companion is a preview, not a claim of complete Laravel
Pennant compatibility.

## Integrated runtime APIs

Import `snapshot_router`, `change_assignments`, `require_features`, `assignment_page` directly from this companion. Existing authentication, data scope and policy requirements apply; consult the corresponding core service docs.
