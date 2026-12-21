# Add ai history turn contract

API module: `pyweb.ai_chat_turn_history_window`.

- `split_history(messages,*,maximum=256)`
- `history_turn_count(messages,**limits)`
- `history_complete(messages,**limits)`
- `latest_turn(messages,**limits)`
- `append_user_turn(messages,content,**limits)`
- `append_assistant_turn(messages,content,**limits)`
- `replace_system_message(messages,content,**limits)`
- `history_last_turns(messages,count,**limits)`
- `history_content_free_report(messages,**limits)`
- `history_for_completion(messages,**limits)`

See regression tests for usage. CI execution pending.
