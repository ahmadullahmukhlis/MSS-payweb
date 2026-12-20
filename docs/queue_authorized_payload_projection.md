# Add authorized queue job payload field projections

Opt-in API; existing defaults unchanged.

```python
from pyweb.queue_authorized_payload_projection import projected_job
# Authorize the actor and use a server-defined field allowlist.
# projected_job(queue, job_id, actor=actor, authorize=authorize, fields=["name"])
```

## Behavior contracts
1. selected fields
2. secret not returned
3. null preserved
4. missing field
5. metadata only
6. unauthorized
7. missing job
8. non object
9. duplicate field
10. field limit

Run `python -m pytest tests/test_queue_authorized_payload_projection.py`.
