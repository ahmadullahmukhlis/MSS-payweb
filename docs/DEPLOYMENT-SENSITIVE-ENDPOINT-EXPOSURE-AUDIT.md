# Production management endpoint exposure audit

Audit direct route registrations in production configuration. Disable default documentation endpoints when not intended to be exposed. Mounted applications, proxy rules and authorization controls require separate inspection.

Run `pytest tests/test_deployment_sensitive_endpoint_exposure_audit.py`.
