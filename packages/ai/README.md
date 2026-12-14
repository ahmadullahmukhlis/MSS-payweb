# MSS PyWeb AI SDK

Provider abstraction, embeddings, retrieval and structured output.

Build with `python -m build packages/ai` and install the resulting wheel alongside the matching core wheel. Import `Provider`, `OpenAICompatible`, `VectorIndex`, `RAG`, `StructuredProvider` from `mss_pyweb_ai`.

Configure OpenAICompatible with a trusted provider endpoint, API key and explicit model identifiers. Use StructuredProvider.generate with a strict Pydantic schema. VectorIndex and RAG are local-memory facilities; provider capabilities, persistent vectors and agent tooling are not automatically included. Never expose provider credentials in application responses.

This is an independent alpha implementation, not a claim of full Laravel parity or a published PyPI package. CI and live integration verification are required.
