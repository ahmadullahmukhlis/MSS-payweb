# Application provider boot contract

Include RequiredBindings among application providers to fail startup when required registrations are absent. All providers register before boot. This is a registration check, not service connectivity or factory health verification.

Run `pytest tests/test_deployment_service_provider_contract.py`.
