# Validate Scout batch checkpoint metadata before acknowledging indexing

The checkpoint boundary validates the batch count, cursor progression and provider task ID before waiting and returning a resume position. An empty batch cannot claim a task or next cursor. Invalid metadata raises rather than falsely advancing the caller's checkpoint. Custom wait callbacks remain responsible for actual task confirmation.
