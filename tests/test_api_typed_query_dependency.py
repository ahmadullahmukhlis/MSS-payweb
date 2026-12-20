import pytest
import asyncio
from fastapi import Request, HTTPException
from pyweb.api_typed_query_dependency import QueryField, typed_query
def run(query, **options):
    fields=options.pop('fields',{'page':QueryField(int,required=True),'tag':QueryField(repeatable=True)})
    req=Request({'type':'http','query_string':query.encode()})
    return asyncio.run(typed_query(fields,**options)(req))

def test_integer_conversion():
    assert run('page=2')=={'page':2}

def test_repeated_values():
    assert run('page=1&tag=a&tag=b')['tag']==['a','b']

def test_missing_required():
    with pytest.raises(HTTPException): run('tag=a')

def test_unknown_key():
    with pytest.raises(HTTPException): run('page=1&x=2')

def test_duplicate_scalar():
    with pytest.raises(HTTPException): run('page=1&page=2')

def test_invalid_integer():
    with pytest.raises(HTTPException): run('page=bad')

def test_blank_rejected():
    with pytest.raises(HTTPException): run('page=1&tag=')

def test_optional_blank():
    assert run('x=',fields={'x':QueryField(allow_blank=True)})=={'x':''}

def test_value_budget():
    with pytest.raises(HTTPException): run('x=ab',fields={'x':QueryField(max_bytes=1)})

def test_pair_budget():
    with pytest.raises(HTTPException): run('page=1&tag=a&tag=b',maximum_pairs=2)
