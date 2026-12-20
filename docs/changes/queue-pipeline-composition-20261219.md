# Add bounded job middleware composition and guarded continuation

- `validate_middleware`
- `compose_pipeline`
- `extend_pipeline`
- `conditional_middleware`
- `single_continuation`
- `guarded_pipeline`
- `authorize_middleware`
- `transform_middleware`
- `result_middleware`
- `pipeline_report`

Test: `python -m pytest -q tests/test_queue_pipeline_composition_20261219.py`. CI pending.

Synchronous callbacks only. Single continuation prevents repeated calls within one middleware invocation, not retries across jobs.
