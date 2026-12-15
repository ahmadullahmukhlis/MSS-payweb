# Implement deterministic AI provider fakes for integration tests

Use FakeProvider for isolated application tests, including RAG, retry and error handling. It consumes explicitly scripted responses, records calls by value and rejects unexpected calls. It implements the existing text/embedding protocol, not all media or streaming APIs. Recorded messages may contain sensitive test data; never use real customer prompts.
