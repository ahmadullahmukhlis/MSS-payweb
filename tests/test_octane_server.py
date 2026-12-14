import pytest
from pyweb.octane_server import ServerConfig, serve

def test_worker_limits_passed_to_uvicorn():
    calls = []
    serve("main:app", config=ServerConfig(workers=4, max_requests=500),
          runner=lambda app, **options: calls.append((app, options)))
    app, options = calls[0]
    assert app == "main:app"
    assert options["workers"] == 4
    assert options["limit_max_requests"] == 500
    assert options["reload"] is False
    assert options["proxy_headers"] is False

@pytest.mark.parametrize("options", [{"workers":0},{"port":65536},{"concurrency":True},{"host":"bad host"}])
def test_invalid_config(options):
    with pytest.raises(ValueError):
        ServerConfig(**options)

def test_invalid_import():
    with pytest.raises(ValueError):
        serve("main:app;cmd", runner=lambda *a, **k: None)
