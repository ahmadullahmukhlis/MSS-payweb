# Reject accidental asynchronous agent tool handlers

Do not serialize coroutine representations as tool output. Close coroutine results and report an explicit synchronous-interface error.
