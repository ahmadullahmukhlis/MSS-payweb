import json
from fastapi import FastAPI
from fastapi.testclient import TestClient
from pyweb import Database
from pyweb.queue import Queue, Job
from pyweb.persistent_webhook_inbox import InboxEvent
from pyweb.converse import telegram_router, agent_reply_handler

def test_verified_private_updates_enqueue_once(tmp_path):
    db = Database('sqlite:///' + str(tmp_path / 'messages.db'))
    Job.__table__.create(db.engine)
    InboxEvent.__table__.create(db.engine)
    queue = Queue(db)
    queue.register('reply', lambda payload: None)
    secret = 'a' * 32
    app = FastAPI()
    app.include_router(telegram_router(queue, secret=secret, bot_name='demo', job_name='reply',
                                        resolve_principal=lambda chat: {'id':1} if chat == 10 else None))
    data = {'update_id': 1, 'message': {'chat': {'id':10,'type':'private'},
             'from': {'id':10,'is_bot':False}, 'text':'hello'}}
    try:
        with TestClient(app) as client:
            path = '/converse/telegram'
            assert client.post(path, json=data).status_code == 403
            headers = {'X-Telegram-Bot-Api-Secret-Token':secret}
            assert client.post(path, json=data, headers=headers).status_code == 204
            assert client.post(path, json=data, headers=headers).status_code == 204
            assert queue.stats() == {'pending':1}
            with db.transaction() as s:
                assert json.loads(Job.query(s).first().payload)['chat_id'] == 10
    finally:
        db.engine.dispose()

def test_reply_rechecks_principal():
    sent = []
    class Registry:
        def run(self, principal, text):
            return text.upper()
    handler = agent_reply_handler(Registry(), lambda chat: {'id':1} if chat == 10 else None,
                                  lambda chat, text: sent.append((chat,text)))
    handler({'chat_id':11,'text':'no','update_id':1})
    handler({'chat_id':10,'text':'yes','update_id':2})
    assert sent == [(10,'YES')]
