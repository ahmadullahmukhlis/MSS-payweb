from fastapi import FastAPI
from pyweb.wayfinder import generate_typescript
import pytest

def test_named_route_generation():
    app = FastAPI()
    @app.get('/orders/{order_id}', name='orders.show')
    def show(order_id: int):
        return {}
    @app.post('/orders', name='orders.store')
    def store():
        return {}
    output = generate_typescript(app, names=['orders.show', 'orders.store'])
    assert '["orders.show"]' in output
    assert '"order_id": string | number' in output
    assert 'encodeURIComponent(String(params["order_id"]))' in output
    assert 'method: "POST" = "POST"' in output
    assert generate_typescript(app, names=['orders.store', 'orders.show']) == output
    with pytest.raises(ValueError):
        generate_typescript(app, names=['absent'])
