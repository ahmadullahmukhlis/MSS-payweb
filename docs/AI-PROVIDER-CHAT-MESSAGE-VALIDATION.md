# Provider chat input contract

Validate text-only chat message shapes and total content bytes before invoking a provider. This adapter is intended for existing framework text chat, not multimodal or native tool-call messages. Byte limits do not establish token usage or cost. Trusted callers must control system message construction.

Run `pytest tests/test_ai_provider_chat_message_validation.py`.
