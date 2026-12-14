"""Public companion interface backed by the matching core framework."""
from pyweb.ai import Provider, OpenAICompatible, VectorIndex, RAG
from pyweb.ai_structured import StructuredProvider
__all__ = ["Provider","OpenAICompatible","VectorIndex","RAG","StructuredProvider"]
