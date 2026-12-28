"""Optional remote cosine-vector indexes with the existing PyWeb RAG interface."""
import hashlib
import json
import math
import re
import uuid
from urllib.parse import urlsplit

import httpx
from sqlalchemy import text as sql
from .ai import VectorIndex


class RemoteIndex(VectorIndex):
    def __init__(self,collection,dimensions):
        if not isinstance(collection,str) or not re.fullmatch(r'[A-Za-z0-9_-]{1,80}',collection):
            raise ValueError('Invalid vector collection')
        if type(dimensions) is not int or not 1<=dimensions<=4096:
            raise ValueError('Invalid dimensions')
        super().__init__(dimensions)
        self.collection=collection

    def vector(self,value):
        if not isinstance(value,(list,tuple)) or len(value)!=self.dimensions:
            raise ValueError('Invalid vector dimensions')
        if any(type(x) not in (int,float) for x in value):
            raise ValueError('Vector values must be numbers')
        try:
            return self.normalize(value)
        except (OverflowError,TypeError,ValueError):
            raise ValueError('Invalid vector') from None

    @staticmethod
    def key(value):
        if not isinstance(value,str) or not 1<=len(value)<=180 or '\x00' in value:
            raise ValueError('Invalid record key')
        return value

    @staticmethod
    def content(value):
        if not isinstance(value,str) or len(value)>100000 or '\x00' in value:
            raise ValueError('Invalid record text')
        return value

    @staticmethod
    def limit(value):
        if type(value) is not int or not 1<=value<=100:
            raise ValueError('Invalid search limit')
        return value


class QdrantVectorIndex(RemoteIndex):
    """One dedicated unnamed cosine-vector collection per trusted scope."""
    def __init__(self,url,collection,dimensions,*,api_key=None,client=None):
        super().__init__(collection,dimensions)
        parsed=urlsplit(url)
        if (not parsed.hostname or parsed.username or parsed.password or parsed.query or
            parsed.fragment or parsed.path not in ('','/') or
            any(c.isspace() or c=='\\' for c in url) or
            not (parsed.scheme=='https' or (parsed.scheme=='http' and parsed.hostname in ('localhost','127.0.0.1','::1')))):
            raise ValueError('Use a trusted HTTPS or loopback Qdrant origin')
        self._owned=client is None
        self.client=client if client is not None else httpx.Client(timeout=15,follow_redirects=False)
        self.base=url.rstrip('/')+'/collections/'+collection
        self.headers={'api-key':api_key} if api_key else {}

    def _request(self,method,path='',**kwargs):
        response=self.client.request(method,self.base+path,headers=self.headers,follow_redirects=False,**kwargs)
        response.raise_for_status()
        body=response.json()
        if not isinstance(body,dict) or body.get('status')!='ok' or 'result' not in body:
            raise ValueError('Unexpected Qdrant response')
        return body['result']

    def initialize(self):
        """Explicit administrative setup; no collection deletion or recreation."""
        try:
            config=self._request('GET')
        except httpx.HTTPStatusError as exc:
            if exc.response.status_code!=404:
                raise
            self._request('PUT',json={'vectors':{'size':self.dimensions,'distance':'Cosine'}})
            config=self._request('GET')
        vectors=config['config']['params']['vectors']
        if not isinstance(vectors,dict) or vectors.get('size')!=self.dimensions or vectors.get('distance')!='Cosine':
            raise ValueError('Qdrant collection dimensions or metric mismatch')

    def point_id(self,key):
        return str(uuid.uuid5(uuid.NAMESPACE_URL,'pyweb:'+self.collection+':'+self.key(key)))

    def put(self,key,vector,text):
        point={'id':self.point_id(key),'vector':self.vector(vector),
               'payload':{'key':key,'text':self.content(text)}}
        self._request('PUT','/points',params={'wait':'true'},json={'points':[point]})

    def search(self,vector,limit=5):
        count=self.limit(limit)
        result=self._request('POST','/points/query',json={'query':self.vector(vector),
            'limit':count,'with_payload':['key','text'],'with_vector':False,'params':{'exact':True}})
        hits=[]
        if len(result['points'])>count:
            raise ValueError('Unexpected vector result count')
        for point in result['points']:
            payload=point['payload']
            key=self.key(payload['key'])
            score=float(point['score'])
            if str(point['id'])!=self.point_id(key) or not math.isfinite(score):
                raise ValueError('Unexpected vector record')
            hits.append({'id':key,'text':self.content(payload['text']),'score':score})
        return sorted(hits,key=lambda hit:(-hit['score'],hit['id']))

    def remove(self,key):
        self._request('POST','/points/delete',params={'wait':'true'},json={'points':[self.point_id(key)]})
        return True  # deletion acknowledged; not an atomic existence check

    def close(self):
        if self._owned:
            self.client.close()


class PgVectorIndex(RemoteIndex):
    """Exact cosine search in a dedicated PostgreSQL table with pgvector installed."""
    def __init__(self,db,collection,dimensions):
        super().__init__(collection,dimensions)
        if db.engine.dialect.name!='postgresql':
            raise ValueError('PgVectorIndex requires PostgreSQL')
        self.db=db
        self._table='pyweb_vec_'+hashlib.sha256(collection.encode()).hexdigest()[:32]

    @property
    def table(self):
        return self._table

    def _checked_table(self):
        if type(self._table) is not str or not re.fullmatch(r'pyweb_vec_[0-9a-f]{32}',self._table):
            raise ValueError('Invalid vector table identifier')
        if type(self.dimensions) is not int or not 1<=self.dimensions<=4096:
            raise ValueError('Invalid dimensions')
        return self._table

    def initialize(self):
        # Only a generated hexadecimal identifier and validated integer are interpolated.
        with self.db.transaction() as session:
            session.execute(sql(f'CREATE TABLE IF NOT EXISTS public.{self._checked_table()} (record_key VARCHAR(180) PRIMARY KEY, content TEXT NOT NULL, embedding vector({self.dimensions}) NOT NULL)'))
            kind=session.execute(sql("""SELECT format_type(a.atttypid,a.atttypmod)
                FROM pg_attribute a JOIN pg_class c ON c.oid=a.attrelid
                JOIN pg_namespace n ON n.oid=c.relnamespace
                WHERE n.nspname='public' AND c.relname=:table AND a.attname='embedding'
                AND a.attnum>0 AND NOT a.attisdropped"""),{'table':self.table}).scalar_one()
            if kind!=f'vector({self.dimensions})':
                raise ValueError('PostgreSQL vector dimensions mismatch')

    def put(self,key,vector,text):
        params={'key':self.key(key),'content':self.content(text),
                'embedding':json.dumps(self.vector(vector),allow_nan=False)}
        with self.db.transaction() as session:
            session.execute(sql(f"""INSERT INTO public.{self._checked_table()}(record_key,content,embedding)
                VALUES (:key,:content,CAST(:embedding AS vector))
                ON CONFLICT (record_key) DO UPDATE SET content=EXCLUDED.content,embedding=EXCLUDED.embedding"""),params)

    def search(self,vector,limit=5):
        params={'embedding':json.dumps(self.vector(vector),allow_nan=False),'limit':self.limit(limit)}
        with self.db.transaction() as session:
            rows=session.execute(sql(f"""SELECT record_key,content,
                1-(embedding <=> CAST(:embedding AS vector)) AS score
                FROM public.{self._checked_table()}
                ORDER BY embedding <=> CAST(:embedding AS vector),record_key LIMIT :limit"""),params)
            return [{'id':row.record_key,'text':row.content,'score':float(row.score)} for row in rows]

    def remove(self,key):
        with self.db.transaction() as session:
            return bool(session.execute(sql(f'DELETE FROM public.{self._checked_table()} WHERE record_key=:key'),
                {'key':self.key(key)}).rowcount)
