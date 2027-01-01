import asyncio
from sqlalchemy.orm import Mapped, mapped_column
from sqlalchemy.ext.asyncio import create_async_engine, async_sessionmaker
from pyweb.database import Model
from pyweb.orm_async_query import AsyncQuery


class BetaAsyncCursorBoundary(Model):
    __tablename__ = "beta_async_cursor_boundary"
    id: Mapped[int] = mapped_column(primary_key=True)


def test_cursor_progress_when_hydration_returns_no_rows(monkeypatch):
    async def exercise():
        engine = create_async_engine("sqlite+aiosqlite://")
        factory = async_sessionmaker(engine)
        try:
            async with engine.begin() as conn:
                await conn.run_sync(BetaAsyncCursorBoundary.__table__.create)
            async with factory.begin() as session:
                session.add_all([BetaAsyncCursorBoundary(id=i) for i in (1,2,3)])
            async with factory.begin() as session:
                class Empty:
                    def unique(self):
                        return self
                    def all(self):
                        return []
                    def close(self):
                        pass
                async def scalars(*args, **kwargs):
                    return Empty()
                monkeypatch.setattr(session, "scalars", scalars)
                result = await AsyncQuery(BetaAsyncCursorBoundary, session).cursor_page_models(size=2)
                assert result["items"] == []
                assert result["has_more"] is True
                assert result["next_cursor"] == (2,)
        finally:
            await engine.dispose()
    asyncio.run(exercise())
