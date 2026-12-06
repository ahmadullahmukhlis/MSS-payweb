from datetime import datetime, timezone
import pytest
from fastapi.testclient import TestClient
from pydantic import BaseModel, Field, ConfigDict
from sqlalchemy.orm import Mapped, mapped_column
from pyweb import Application, Database, Model
from pyweb.resources import Resource


class PublicUser(BaseModel):
    model_config = ConfigDict(extra='allow')
    id: int
    name: str = Field(serialization_alias='displayName')


class PrivateUser(PublicUser):
    password_hash: str


class UserResource(Resource):
    schema = PublicUser


class ResourceTestUser(Model):
    __tablename__ = 'test_resource_users'
    id: Mapped[int] = mapped_column(primary_key=True)
    name: Mapped[str]
    password_hash: Mapped[str]


def test_explicit_fields_and_aliases():
    user = PrivateUser(id=1, name='Ada', password_hash='secret', internal='hidden')
    assert UserResource.one(user) == {'data': {'id': 1, 'displayName': 'Ada'}}
    assert UserResource.one({'id': 1, 'name': 'Ada', 'password_hash': 'secret'}) == UserResource.one(user)


def test_sqlalchemy_collection_and_page(tmp_path):
    db = Database(f'sqlite:///{tmp_path / "resource.sqlite"}')
    ResourceTestUser.__table__.create(db.engine)
    with db.transaction() as session:
        for i in range(1, 4):
            ResourceTestUser.create(session, id=i, name=f'User {i}', password_hash='secret')
        query = ResourceTestUser.query(session).order_by('id')
        result = UserResource.paginated(query, page=2, per_page=2)
        assert result == {'data': [{'id': 3, 'displayName': 'User 3'}], 'meta': {'total': 3, 'page': 2, 'per_page': 2, 'last_page': 2}}
        assert len(UserResource.collection(query.get())['data']) == 3
        assert UserResource.paginated(query, page=3, per_page=2)['data'] == []


def test_invalid_metadata():
    with pytest.raises(ValueError):
        UserResource.from_page({'data': [], 'total': 4, 'page': 1, 'per_page': 2, 'last_page': 4})


def test_http_json_and_datetime():
    class Timestamp(BaseModel):
        created: datetime
    class TimestampResource(Resource):
        schema = Timestamp
    app = Application()
    @app.get('/resource')
    def resource():
        return TimestampResource.one({'created': datetime(2026, 1, 1, tzinfo=timezone.utc)})
    with TestClient(app) as client:
        assert client.get('/resource').json() == {'data': {'created': '2026-01-01T00:00:00Z'}}
