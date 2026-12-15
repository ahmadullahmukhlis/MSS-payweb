import importlib
import importlib.util
from pathlib import Path
import tomllib

def test_ai_companion_contract():
    root=Path(__file__).resolve().parents[1]/"packages"/"ai"
    manifest=tomllib.loads((root/"pyproject.toml").read_text())["project"]
    assert manifest["name"]=="mss-pyweb-ai"
    assert "mss-pyweb=="+manifest["version"] in manifest["dependencies"]
    spec=importlib.util.spec_from_file_location("mss_pyweb_ai",root/"src"/"mss_pyweb_ai"/"__init__.py")
    companion=importlib.util.module_from_spec(spec)
    spec.loader.exec_module(companion)
    expected=["Provider","OpenAICompatible","VectorIndex","RAG","StructuredProvider"]
    expected += ["stream_text","CompletionResult","complete_with_usage","speech","transcribe","generate_png","CachedEmbeddings","EmbeddingCache","complete_with_fallback"]
    assert companion.__all__==expected and len(expected)==len(set(expected))
    for mod,names in [["ai",["Provider","OpenAICompatible","VectorIndex","RAG"]],["ai_structured",["StructuredProvider"]]]+[["ai_stream",["stream_text"]],["ai_usage",["CompletionResult","complete_with_usage"]],["ai_audio",["speech","transcribe"]],["ai_image_generation",["generate_png"]],["ai_embedding_cache_adapter",["CachedEmbeddings"]],["ai_embedding_cache",["EmbeddingCache"]],["ai_failover",["complete_with_fallback"]]]:
        core=importlib.import_module("pyweb."+mod)
        for symbol in names:assert getattr(companion,symbol) is getattr(core,symbol)
