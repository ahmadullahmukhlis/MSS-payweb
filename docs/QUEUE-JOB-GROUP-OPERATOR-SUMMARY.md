# Queue group operator status projection

Project existing group state for trusted operator interfaces after group-level authorization. The result excludes job payloads and does not alter the group. Authorization policies must account for tenant ownership.

Run `pytest tests/test_queue_job_group_operator_summary.py`.
