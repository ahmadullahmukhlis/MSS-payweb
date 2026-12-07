"""Disposable vector-service integration test. Never point at a production service."""
import os
import secrets
import time
import httpx
from sqlalchemy import text
from pyweb import Database
from pyweb.vector_adapters import QdrantVectorIndex,PgVectorIndex


def exercise(make):
    name='ci_'+secrets.token_hex(8)
    first=make(name);other=make(name+'_other')
    try:
        first.initialize();other.initialize()
        first.put('a',[1,0],'first');first.put('b',[0,1],'second')
        other.put('a',[1,0],'isolated')
        assert first.search([1,0],1)[0]['text']=='first'
        assert other.search([1,0],1)[0]['text']=='isolated'
        first.put('a',[1,0],'updated')
        assert first.search([1,0],1)[0]['text']=='updated'
        assert first.remove('a')
        assert [hit['id'] for hit in first.search([1,0])]==['b']
        assert other.search([1,0])[0]['text']=='isolated'
    finally:
        for index in (first,other):
            if hasattr(index,'close'):index.close()


def main():
    url=os.environ['PYWEB_TEST_QDRANT_URL']
    for _ in range(60):
        try:
            if httpx.get(url+'/readyz',timeout=1).status_code==200:break
        except httpx.RequestError:pass
        time.sleep(1)
    else:raise RuntimeError('Qdrant did not become ready')
    db=Database(os.environ['PYWEB_TEST_PGVECTOR_URL'])
    try:
        with db.transaction() as session:session.execute(text('CREATE EXTENSION IF NOT EXISTS vector'))
        exercise(lambda name:QdrantVectorIndex(url,name,2))
        exercise(lambda name:PgVectorIndex(db,name,2))
    finally:db.engine.dispose()
    print('PASS: real Qdrant and pgvector upsert, cosine search, isolation and deletion')


if __name__=='__main__':main()
