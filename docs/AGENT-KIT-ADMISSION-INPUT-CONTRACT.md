# Align synchronous and queued agent submission validation

The shared Question schema rejects blank, non-string, oversized and extra-field inputs before either the synchronous or queued route can create a run. Valid text is preserved. Existing queued helper validation remains an independent internal boundary.
