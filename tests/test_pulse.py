from pyweb import Database
from pyweb.request_diagnostics import RequestEntry
from pyweb.pulse import Pulse

def test_historical_bounded_route_analytics(tmp_path):
    db = Database('sqlite:///' + str(tmp_path / 'pulse.db'))
    RequestEntry.__table__.create(db.engine)
    try:
        assert Pulse(db).requests(now=1000)['total']['requests'] == 0
        with db.transaction() as s:
            for i, stamp, route, status, duration in [(1,999,'/orders/{id}',200,10),
                (2,998,'/orders/{id}',503,30),(3,995,'/other',200,5),(4,1,'/old',500,100)]:
                s.add(RequestEntry(request_id=f'{i:032x}', route=route, method='GET',
                    status=status, duration_ms=duration, queries=2, incomplete=False, recorded=stamp))
        result = Pulse(db).requests(minutes=1, limit=1, now=1000)
        assert result['total']['requests'] == 3
        assert result['total']['server_errors'] == 1
        assert result['total']['queries'] == 6
        assert result['routes'] == [{'route':'/orders/{id}', 'method':'GET',
            'requests':2,'server_errors':1,'mean_ms':20.0,'max_ms':30,'queries':4}]
    finally:
        db.engine.dispose()
