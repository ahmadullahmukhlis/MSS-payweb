# Add whole-turn chat history selection under message and byte limits

Opt-in API; existing defaults unchanged.

```python
from pyweb.ai_chat_turn_history_window import history_window
history_window([{"role":"user","content":"Hello"}],max_messages=10)
```

## Behavior contracts
1. all fit
2. recent user
3. whole turn
4. byte limit
5. latest pair
6. no system
7. latest too large
8. invalid order
9. incomplete prior
10. multiple system

Run `python -m pytest tests/test_ai_chat_turn_history_window.py`.
