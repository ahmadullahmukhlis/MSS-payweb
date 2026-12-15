# Add scoped stalled agent-run inventory and explicit operator reconciliation

This internal operator API never treats elapsed time alone as proof of worker death. The application must independently establish that the worker is fenced or stopped before confirming abandonment. The conditional update protects the recorded run state; it does not undo side effects or fence a worker. No automatic retries or public endpoints are added.
