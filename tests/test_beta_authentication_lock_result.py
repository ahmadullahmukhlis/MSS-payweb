from fastapi import FastAPI
import asyncio
import httpx
from pyweb.auth import Auth,User,Token,AccountState
from pyweb.database import Database


def test_bearer_login_and_revocation_with_real_database():
    db=Database("sqlite://")
    try:
        User.__table__.create(db.engine)
        Token.__table__.create(db.engine)
        AccountState.__table__.create(db.engine)
        auth=Auth(db,secure_cookies=False)
        app=FastAPI()
        app.include_router(auth.router,prefix="/api")
        credentials={"email":"beta@example.test","password":"Beta-test-passphrase-2027!"}
        async def exercise():
            async with httpx.AsyncClient(transport=httpx.ASGITransport(app=app),base_url="http://testserver") as client:
                response=await client.post("/api/auth/register",json=credentials)
                assert response.status_code==201
                response=await client.post("/api/auth/login",json=credentials)
                assert response.status_code==200
                headers={"Authorization":"Bearer "+response.json()["access_token"]}
                assert (await client.get("/api/auth/me",headers=headers)).status_code==200
                assert (await client.post("/api/auth/logout",headers=headers)).status_code==204
                assert (await client.get("/api/auth/me",headers=headers)).status_code==401
        asyncio.run(exercise())
    finally:db.dispose()
