# Nested REST resource routing

Register nested REST routes on PyWeb Router. Controllers must explicitly validate parent ownership and scope child records; routing alone does not enforce authorization.

Run `pytest tests/test_core_router_nested_resources.py`.
