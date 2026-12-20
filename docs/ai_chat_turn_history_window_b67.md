# Expose privacy-safe chat window utilization reports

- Count original messages
- Count discarded messages
- Count retained messages
- Calculate UTF-8 byte usage
- Report discarded bytes
- Report remaining byte capacity
- Report remaining message capacity
- Indicate system instruction retention
- Indicate latest turn completion
- Exclude conversation content from diagnostics

Run `python -m pytest tests/test_b67_ai_chat_turn_history_window.py -q`. Acceptance tests added; execution pending CI.