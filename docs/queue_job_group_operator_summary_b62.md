# Add authorized job-group progress and defensive snapshot isolation

Progress counts terminal states, not successful completion. Authorization precedes the database lookup.

Ten regression cases.

Run `pytest tests/test_queue_job_group_operator_summary.py tests/test_queue_job_group_operator_summary_b62.py`.
