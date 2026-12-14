# Installed package resource completeness verification

Run after installing a built wheel in an isolated environment to verify required templates and resources are present through importlib.resources. This does not verify template rendering.

Run `pytest tests/test_release_installed_resource_contract.py`.
