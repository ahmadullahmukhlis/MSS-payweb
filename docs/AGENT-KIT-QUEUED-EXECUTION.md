# Implement atomic queued Agent Kit execution with owner reauthorization

Mount queued_agent_router alongside the existing run-status endpoint. Register agent_job before accepting submissions. The run and job are created in one transaction; the worker re-resolves identity and admission. Duplicate delivery cannot rerun a claimed run. A crash after claim can leave it running; do not blindly replay side-effectful tools. Questions are persisted in queue payloads, so configure access, encryption and retention. No live AI service is needed for the regression test.
