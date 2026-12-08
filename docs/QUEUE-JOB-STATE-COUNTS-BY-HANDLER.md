# Per-handler queue state metrics

Collect grouped queue metrics for explicitly approved handler names. Use in authenticated operator dashboards; the snapshot can change immediately and contains no job payloads. Large job tables may need appropriate indexes.

Run `pytest tests/test_queue_job_state_counts_by_handler.py`.
