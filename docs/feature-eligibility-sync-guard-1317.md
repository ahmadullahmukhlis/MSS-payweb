# Reject asynchronous feature eligibility callbacks

Use the existing synchronous callback guard to reject and close accidental asynchronous eligibility coroutines rather than silently leaking them.
