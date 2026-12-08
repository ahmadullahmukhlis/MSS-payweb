# Request-scoped Inertia shared prop pipeline

Pass SharedProps as the shared callback of Inertia. Providers are evaluated per request and may return lazy props. Rejects collisions between providers; the existing Inertia adapter still permits explicit page props to override shared props.

Run `pytest tests/test_inertia_shared_prop_pipeline.py`.
