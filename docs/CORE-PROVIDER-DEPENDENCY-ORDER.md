# Service provider dependency ordering

Pass ordered_providers to Application(providers=...). Provider classes may declare requires as a tuple of provider types. Registration remains synchronous and uses trusted code.

Run `pytest tests/test_core_provider_dependency_order.py`.
