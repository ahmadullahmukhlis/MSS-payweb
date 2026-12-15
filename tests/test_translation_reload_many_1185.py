import pytest
from pyweb.localization import Translator

def test_reload_many_rolls_back_cache(tmp_path):
    en=tmp_path/"en.json"
    ps=tmp_path/"ps.json"
    en.write_text('{"name":"old"}',encoding="utf-8")
    ps.write_text('{"name":"old"}',encoding="utf-8")
    translator=Translator(tmp_path)
    translator.catalog("en")
    translator.catalog("ps")
    en.write_text('{"name":"new"}',encoding="utf-8")
    ps.write_text('{',encoding="utf-8")
    with pytest.raises(ValueError):translator.reload_many(["en","ps"])
    assert translator.catalog("en")["name"]=="old"
    assert translator.catalog("ps")["name"]=="old"
    ps.write_text('{"name":"new"}',encoding="utf-8")
    assert translator.reload_many(["en","ps"])["en"]["name"]=="new"
