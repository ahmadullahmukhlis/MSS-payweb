# Add bounded chat message preparation and role validation

Ten operations:
- `message_bytes`
- `prepare_messages`
- `usage_report`
- `role_counts`
- `append_message`
- `with_system_prompt`
- `require_user_message`
- `last_user_message`
- `with_budget`
- `complete_user_chat`

Run `python -m pytest -q tests/test_chat_input_contracts_20261217.py`. CI pending.
Byte counts cover content, not provider tokenization or transport overhead.
