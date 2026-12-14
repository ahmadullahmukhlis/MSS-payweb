import re

import pytest
from fastapi import FastAPI, Request
from fastapi.testclient import TestClient

from pyweb import Database
from pyweb.log_context import RequestContextMiddleware, current_context
from pyweb.request_diagnostics import Diagnostics, RequestEntry, RequestDiagnosticsMiddleware


@pytest.mark.parametrize('diagnostics_outermost', [True, False])
def test_correlation_matches_logs_response_and_diagnostics(tmp_path, diagnostics_outermost):
    db = Database('sqlite:///' + str(tmp_path / 'correlation.db'))
    RequestEntry.__table__.create(db.engine)
    diag = Diagnostics(db)
    app = FastAPI()
    if diagnostics_outermost:
        app.add_middleware(RequestContextMiddleware)
        app.add_middleware(RequestDiagnosticsMiddleware, diagnostics=diag)
    else:
        app.add_middleware(RequestDiagnosticsMiddleware, diagnostics=diag)
        app.add_middleware(RequestContextMiddleware)

    @app.get('/orders/{order_id}')
    def order(request: Request, order_id: str):
        return {'log': current_context()['request_id'], 'state': request.state.request_id}

    try:
        with TestClient(app) as client:
            ids = []
            for _ in range(2):
                response = client.get('/orders/private-value', headers={'X-Request-ID': 'a' * 32})
                identifier = response.headers['x-request-id']
                assert re.fullmatch(r'[a-f0-9]{32}', identifier)
                assert identifier != 'a' * 32
                assert response.json() == {'log': identifier, 'state': identifier}
                ids.append(identifier)
            assert len(set(ids)) == 2
        entries = diag.listing()['entries']
        assert {entry['request_id'] for entry in entries} == set(ids)
        assert all(entry['route'] == '/orders/{order_id}' for entry in entries)
        assert current_context() == {}
    finally:
        diag.close()
        db.engine.dispose()
