import json
from pyweb.localization import Translator,LocaleContext
import pytest

@pytest.fixture
def ctx(tmp_path):
    (tmp_path/'en.json').write_text(json.dumps({'hello':'Hello :name','count':'one|other'}))
    (tmp_path/'ps.json').write_text(json.dumps({'hello':'Salam :name'}))
    return LocaleContext(Translator(tmp_path))

def test_current(ctx):
    assert ctx.current()=='en'
def test_set(ctx):
    ctx.set('ps')
    assert ctx.current()=='ps'
def test_reset(ctx):
    token=ctx.set('ps')
    ctx.reset(token)
    assert ctx.current()=='en'
def test_using(ctx):
    with pytest.raises(RuntimeError):
        with ctx.using('ps'):
            assert ctx.current()=='ps'
            raise RuntimeError()
    assert ctx.current()=='en'
def test_get(ctx):
    with ctx.using('ps'):
        assert ctx.get('hello',name='A')=='Salam A'
def test_exact(ctx):
    assert ctx.exact('hello',name='A')=='Hello A'
def test_strict(ctx):
    assert ctx.strict('hello',name='A')=='Hello A'
def test_has(ctx):
    with ctx.using('ps'):
        assert not ctx.has('count',fallback=False)
        assert ctx.has('count')
def test_choice(ctx):
    ctx.translator.choice=lambda key,count,**kw:(key,count,kw['locale'])
    assert ctx.choice('count',2)==('count',2,'en')
def test_source(ctx):
    with ctx.using('ps'):
        assert ctx.source('count')=='en'

def test_async_context_isolation(ctx):
    import asyncio
    async def worker(locale):
        with ctx.using(locale):
            await asyncio.sleep(0)
            return ctx.current()
    async def run():
        return await asyncio.gather(worker('ps'),worker('en'))
    assert asyncio.run(run())==['ps','en']
