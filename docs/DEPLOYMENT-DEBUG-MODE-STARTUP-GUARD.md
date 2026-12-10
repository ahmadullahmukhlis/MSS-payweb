# Production debug mode startup enforcement

Register this provider only in production configuration to reject debug-enabled applications at boot. Both framework settings and FastAPI debug mode must be disabled. This does not inspect downstream exception handlers.

Run `pytest tests/test_deployment_debug_mode_startup_guard.py`.
