import asyncio
import pytest
from pyweb.mcp_server import Tool, Resource, Prompt, create_server

def test_reject_duplicate_before_sdk_load():
    with pytest.raises(ValueError, match='Duplicate'):
        create_server('demo', tools=[Tool('read', lambda: 1), Tool('read', lambda: 2)])
    with pytest.raises(ValueError):
        create_server('invalid name')

def test_sdk_registration():
    pytest.importorskip('mcp.server.fastmcp')
    def add(a: int, b: int) -> int:
        return a+b
    def read() -> str:
        return 'public document'
    def greeting(name: str) -> str:
        return 'Hello '+name
    server = create_server('demo', tools=[Tool('add', add, 'Add two values')],
                           resources=[Resource('docs://intro', read)],
                           prompts=[Prompt('greeting', greeting)])
    async def inspect():
        assert {t.name for t in await server.list_tools()} == {'add'}
        assert {p.name for p in await server.list_prompts()} == {'greeting'}
        assert len(await server.list_resources()) == 1
    asyncio.run(inspect())
