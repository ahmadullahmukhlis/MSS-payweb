from fastapi import FastAPI, Header
from fastapi.testclient import TestClient
from sqlalchemy import JSON, create_engine
from sqlalchemy.orm import Mapped, mapped_column, Session
from pyweb.database import Model
from pyweb.widget_routes import widget_router, date_range, ordered_ids


class WidgetRecord(Model):
    __tablename__ = "widget_route_records"
    id: Mapped[int] = mapped_column(primary_key=True)
    owner: Mapped[int]
    period: Mapped[dict] = mapped_column(JSON)
    ordering: Mapped[list] = mapped_column(JSON)


def test_widget_database_persistence(tmp_path):
    engine = create_engine("sqlite:///" + str(tmp_path / "widgets.db"))
    WidgetRecord.__table__.create(engine)
    with Session(engine) as session:
        session.add(WidgetRecord(id=1, owner=1, period={}, ordering=[]))
        session.commit()

    class DB:
        def dependency(self):
            with Session(engine) as session:
                try:
                    yield session
                    session.commit()
                except BaseException:
                    session.rollback()
                    raise

    def current_user(authorization: str | None = Header(default=None)):
        return {"one": 1, "two": 2, "readonly": 1}.get(authorization)

    app = FastAPI()
    app.include_router(widget_router(
        DB(), WidgetRecord, path="/api/widgets", current_user=current_user,
        scope=lambda q, u, r: q.where("owner", u),
        authorize=lambda u, action, row, field: field == "period" or u == 1,
        validators={"period": date_range, "ordering": ordered_ids},
    ))
    try:
        with TestClient(app) as client:
            path = "/api/widgets/1"
            headers = {"Authorization": "one"}
            period = {"from": "2026-01-01", "to": "2026-01-31"}
            assert client.put(path, json={"period": period}).status_code == 401
            assert client.put(path, headers={"Authorization": "two"}, json={"period": period}).status_code == 404
            assert client.put(path, headers=headers, json={"owner": 2}).status_code == 422
            assert client.put(path, headers=headers, json={"period": {"from": "2026-02-01", "to": "2026-01-01"}}).status_code == 422
            assert client.put(path, headers=headers, json={"ordering": [1, 1]}).status_code == 422
            assert client.put(path, headers=headers, json={"period": period, "ordering": []}).status_code == 422
            assert client.put(path, headers=headers, json={"period": period}).status_code == 200
            assert client.put(path, headers=headers, json={"ordering": [3, 1, 2]}).status_code == 200
        with Session(engine) as session:
            row = session.get(WidgetRecord, 1)
            assert row.period == period
            assert row.ordering == [3, 1, 2]
            assert row.owner == 1
    finally:
        engine.dispose()
