# MSS PyWeb nova

Build administrative resources with explicit column allowlists and row authorization. Mount the authenticated read-only dashboard, action and CRUD routers separately. Mutations require application-owned schemas, callbacks and browser CSRF protection.

Build with `python -m build packages/nova` and install the matching core wheel together with this companion. The existing wheel validation workflow discovers this manifest. No publication or full Laravel package parity is claimed.
