# Reactive component application provider

Register the existing Components service and mount its routes through the Application provider lifecycle. Supply the actual authentication dependency and route-level CSRF protection where cookie authentication is used.

Run `pytest tests/test_reactive_component_router_provider.py`.
