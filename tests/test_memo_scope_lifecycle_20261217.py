import pytest
from pyweb import cache_bounded_memoization_scope as m

def test_contains():
    s=m.MemoScope();s.remember("a",lambda:None);assert s.contains("a")

def test_get():
    assert m.MemoScope().get("a",7)==7

def test_remaining():
    assert m.MemoScope(limit=2).remaining()==2

def test_keys():
    s=m.MemoScope();s.remember("a",lambda:1);assert s.keys()==("a",)

def test_remember_many():
    s=m.MemoScope(limit=2);assert s.remember_loaders({"a":lambda:1,"b":lambda:2})=={"a":1,"b":2}

def test_forget_many():
    s=m.MemoScope();s.remember("a",lambda:1);assert s.forget_many(["a","b"])==1

def test_replace():
    s=m.MemoScope();s.remember("a",lambda:1);assert s.replace("a",2)==2

def test_pop():
    s=m.MemoScope();s.remember("a",lambda:1);assert s.pop("a")==1 and not s.contains("a")

def test_snapshot():
    s=m.MemoScope();s.remember("a",lambda:1);d=s.snapshot();d["a"]=2;assert s.get("a")==1

def test_fork():
    s=m.MemoScope();s.remember("a",lambda:1);f=s.fork();f.clear();assert s.contains("a")
