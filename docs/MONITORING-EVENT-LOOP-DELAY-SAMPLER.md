# Asynchronous event loop delay sampler

Run a bounded async sampler on the event loop being monitored. Delay includes scheduling and clock overhead. Cancellation propagates. The helper does not launch a background task or establish a production latency SLA.

Run `pytest tests/test_monitoring_event_loop_delay_sampler.py`.
