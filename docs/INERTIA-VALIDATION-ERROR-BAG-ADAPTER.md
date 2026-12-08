# Inertia named validation error bags

Pass error_bag output as the errors argument to Inertia.render. Use application-owned messages, not raw validator exceptions or secrets. Named bags separate form errors on shared pages.

Run `pytest tests/test_inertia_validation_error_bag_adapter.py`.
