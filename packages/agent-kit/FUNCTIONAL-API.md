# Agent Kit functional APIs

Import `enqueue_run`, `agent_job`, `queued_agent_router`, `run_page`, `delete_run`, `cancel_pending_run` directly from `mss_pyweb_agent_kit`.

Register agent_job with the durable queue and a trusted principal resolver. Mount queued_agent_router alongside agent_kit_router. Derive owners from authenticated principals for run_page, delete_run and cancel_pending_run. Pending cancellation is atomic; running operations may not be safely interrupted or retried after a crash. Questions in queue payloads need retention and access controls.
