# Handle excessively nested maintenance markers safely

Treat parser recursion failures as malformed maintenance state, retaining the service's fail-closed policy.
