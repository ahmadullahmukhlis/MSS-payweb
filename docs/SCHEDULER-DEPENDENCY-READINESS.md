# Scheduler dependency readiness wrapper

Register the wrapper as a synchronous scheduler callback to skip tasks when trusted readiness probes fail. A skipped occurrence is not automatically rescheduled. Probe exceptions propagate.

Run `pytest tests/test_scheduler_dependency_readiness.py`.
