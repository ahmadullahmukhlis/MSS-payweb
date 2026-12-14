# Queue dashboard

Mount dashboard_router with the existing Queue, authenticated dependency and explicit operator policy. /horizon renders a server-side dashboard; /horizon/metrics exposes aggregate backlog, worker and attempt metrics. Enable and migrate worker supervision and history separately. No payloads, error strings or mutation controls are shown. This is a read-only SQL-backed dashboard, not Redis Horizon protocol compatibility or a complete SPA.
