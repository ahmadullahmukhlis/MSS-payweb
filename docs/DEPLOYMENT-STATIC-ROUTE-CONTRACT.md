# Application HTTP route deployment contract

Verify required API route registrations in deployment smoke tests. Run after all providers boot. Mounted subapplications require separate inspection; route presence does not prove availability or authorization.

Run `pytest tests/test_deployment_static_route_contract.py`.
