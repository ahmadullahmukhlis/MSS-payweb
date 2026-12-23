
import asyncio
import json
import pytest
from pyweb.localization import Translator,LocaleContext

def test_context_scopes(tmp_path):
    (tmp_path/"en.json").write_text(json.dumps({"hello":"Hello :name","bye":"Bye"}))
    (tmp_path/"fr.json").write_text(json.dumps({"hello":"Bonjour :name"}))
    context=LocaleContext(Translator(tmp_path))
    assert context.is_default()
    with context.using("fr"):
        assert context.is_current("fr")
        assert not context.is_default()
        assert context.run_in("en",context.current)=="en"
        assert context.current()=="fr"
        assert context.fork().default=="fr"
        with context.using_default():
            assert context.current()=="en"
        assert context.has_current_catalog()
        assert "bye" not in context.raw_catalog()
        assert context.require_keys(["bye"]) is context
        with pytest.raises(LookupError):
            context.require_keys(["bye"],fallback=False)
        assert context.render_entries({"hello":{"name":"Ali"}})=={"hello":"Bonjour Ali"}
    assert context.current()=="en"

def test_async_isolation(tmp_path):
    context=LocaleContext(Translator(tmp_path))
    async def scenario():
        async def current():
            await asyncio.sleep(0)
            return context.current()
        assert await asyncio.gather(context.run_async_in("fr",current),context.run_async_in("de",current))==["fr","de"]
        assert context.current()=="en"
    asyncio.run(scenario())
