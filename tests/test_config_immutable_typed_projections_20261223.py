
import pytest
from pyweb.config_cache import Config

def test_immutable_configuration():
    c=Config({"app":{"name":"demo","port":80,"hosts":["a","b"]}})
    assert c.require_many(["app.name","app.port"])=={"app.name":"demo","app.port":80}
    assert c.present(["app.name","missing"])==("app.name",)
    assert c.namespace("app").string("name")=="demo"
    assert c.with_values({"app.port":443,"app.debug":False}).integer("app.port")==443
    assert c.without_many(["app.port","app.name"]).mapping("app")=={"hosts":["a","b"]}
    assert c.with_default("app.port",443).integer("app.port")==80
    assert c.with_default("app.debug",False).boolean("app.debug") is False
    assert c.nonblank_string("app.name")=="demo"
    assert c.bounded_integer("app.port",1,65535)==80
    assert c.string_array("app.hosts")==("a","b")
    assert c.map_value("app.port",lambda n:n+1).integer("app.port")==81
    assert c.integer("app.port")==80
    with pytest.raises(ValueError):
        c.bounded_integer("app.port",100,200)
    with pytest.raises(KeyError):
        c.require_many(["missing"])
