"""Public companion interface backed by the matching core framework."""
from pyweb.ai import Provider, OpenAICompatible, VectorIndex, RAG
from pyweb.ai_structured import StructuredProvider
__all__ = ["Provider","OpenAICompatible","VectorIndex","RAG","StructuredProvider"]
from pyweb.ai_stream import stream_text
from pyweb.ai_usage import CompletionResult, complete_with_usage
from pyweb.ai_audio import speech, transcribe
from pyweb.ai_image_generation import generate_png
from pyweb.ai_embedding_cache_adapter import CachedEmbeddings
from pyweb.ai_embedding_cache import EmbeddingCache
from pyweb.ai_failover import complete_with_fallback
__all__ += ["stream_text","CompletionResult","complete_with_usage","speech","transcribe","generate_png","CachedEmbeddings","EmbeddingCache","complete_with_fallback"]
