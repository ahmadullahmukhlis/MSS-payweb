# Add atomic policy-checked administrative bulk record actions

Call execute_bulk with an explicitly registered action and at most 100 distinct record IDs. Each record is locked and checked with current scope and action policy. Database changes roll back as one transaction on failure. Handlers must avoid external side effects and must not commit independently. SQLite does not offer server-style row locks; production concurrency tests remain necessary.
