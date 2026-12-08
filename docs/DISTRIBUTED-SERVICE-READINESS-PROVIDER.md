# Aggregated dependency readiness provider

Register trusted synchronous dependency probes through Application providers. Responses expose only aggregate readiness; individual checks must enforce their own network deadlines. Restrict access to operational infrastructure where appropriate.

Run `pytest tests/test_distributed_service_readiness_provider.py`.
