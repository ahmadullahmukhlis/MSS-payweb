# queue-job-dependency-graph

Plan a topological job order, deduplicate dependencies and reject unknown or cyclic edges before dispatch. Does not execute jobs.

Import from `pyweb.queue_job_dependency_graph`. Run `python -m pytest tests/test_queue_job_dependency_graph_1470.py`.
