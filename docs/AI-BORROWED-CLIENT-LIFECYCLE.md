# Preserve caller-owned HTTP clients in compatible AI providers

OpenAICompatible now follows the framework's ServiceHttp ownership contract. A caller-supplied client remains caller-owned; an internally created client is closed by close or context-manager exit. Existing applications relying on implicit closing of a borrowed client must close it explicitly.
