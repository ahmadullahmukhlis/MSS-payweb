"""Meilisearch engine with one trusted index per security boundary."""
import json
import re
import time
from .http_client import ServiceHttp
from .storage_atomic_json_document import document_bytes,document_decode

def _key(value):
    if not isinstance(value, str) or not re.fullmatch(r"[A-Za-z0-9_-]{1,120}", value):
        raise ValueError("Invalid search identifier")
    return value

def _validate_index_json(value,depth=0):
    """Accept only native JSON values; do not silently coerce tuples or keys."""
    if depth>64:
        raise ValueError("JSON nesting exceeded")
    if type(value) is dict:
        for key,item in value.items():
            if type(key) is not str:
                raise ValueError("JSON object keys must be strings")
            _validate_index_json(item,depth+1)
    elif type(value) is list:
        for item in value:
            _validate_index_json(item,depth+1)
    elif type(value) not in (str,int,float,bool,type(None)):
        raise TypeError("Expected native JSON value")

class MeiliEngine:
    def __init__(self, base_url, token, index, *, fields, client=None, filterable=(), sortable=()):
        self.index = _key(index)
        if not isinstance(fields,(list,tuple,set,frozenset)) or any(not isinstance(f,str) for f in fields):
            raise ValueError("Invalid search field catalog")
        self.fields = frozenset(fields)
        if len(self.fields)!=len(fields):raise ValueError("Duplicate search fields")
        if not self.fields or "id" not in self.fields or len(self.fields) > 64:
            raise ValueError("Explicit fields including id required")
        for field in self.fields:
            _key(field)
        from .scout_query_options import field_catalog
        self.filterable=field_catalog(self.fields,filterable)
        self.sortable=field_catalog(self.fields,sortable)
        self.transport = ServiceHttp(base_url, client=client)
        self.http = self.transport.with_token(token)

    def close(self):
        self.transport.close()

    def __enter__(self):
        return self

    def __exit__(self,*exc):
        self.close()

    def _call(self, method, path, **kwargs):
        response = self.http.request(method, path, **kwargs)
        response.raise_for_status()
        result = response.json()
        if not isinstance(result, dict):
            raise ValueError("Invalid search response")
        return result

    def index_documents(self, documents):
        if not isinstance(documents, (list, tuple)) or not 1 <= len(documents) <= 500:
            raise ValueError("Invalid index batch")
        items = []
        for document in documents:
            if not isinstance(document, dict) or "id" not in document or set(document) - self.fields:
                raise ValueError("Unexpected document fields")
            _key(document["id"])
            _validate_index_json(document)
            raw=document_bytes(document,maximum=1048576)
            items.append(document_decode(raw,maximum=1048576))
        if len({row["id"] for row in items}) != len(items):
            raise ValueError("Duplicate document identifiers")
        if len(json.dumps(items, allow_nan=False).encode()) > 1048576:
            raise ValueError("Index batch too large")
        return self._task(self._call("POST", f"/indexes/{self.index}/documents",
                                    params={"primaryKey": "id"}, json=items))

    def get_document(self,identity,*,fields=None):
        """Retrieve only configured document fields from the configured index."""
        identity=_key(identity)
        selected=self.fields
        if fields is not None:
            if not isinstance(fields,(list,tuple)) or not 1<=len(fields)<=64 or any(not isinstance(f,str) or f not in self.fields for f in fields) or len(set(fields))!=len(fields) or "id" not in fields:
                raise ValueError("Invalid search field selection")
            selected=frozenset(fields)
        row=self._call("GET",f"/indexes/{self.index}/documents/{identity}",
                       params={"fields":",".join(sorted(selected))})
        if row.get("id")!=identity:raise ValueError("Invalid search result identity")
        return {field:row[field] for field in selected if field in row}

    def delete(self, identity):
        return self._task(self._call("DELETE", f"/indexes/{self.index}/documents/{_key(identity)}"))

    def delete_documents(self,identities):
        """Submit a bounded delete batch to the configured index."""
        if not isinstance(identities,(list,tuple)) or not 1<=len(identities)<=500:
            raise ValueError("Invalid delete batch")
        ids=[_key(identity) for identity in identities]
        if len(set(ids))!=len(ids):raise ValueError("Duplicate document identifiers")
        return self._task(self._call("POST",f"/indexes/{self.index}/documents/delete-batch",json=ids))

    def _task(self, result):
        task = result.get("taskUid")
        if type(task) is not int or not 0<=task<2**63:
            raise ValueError("Invalid task identifier")
        return task

    def search(self, term, *, limit=20, offset=0, fields=None, filters=(), sort=()):
        return self._search_page(term,limit=limit,offset=offset,fields=fields,filters=filters,sort=sort)["hits"]

    def search_page(self,term,*,limit=20,offset=0,fields=None,filters=(),sort=()):
        return self._search_page(term,limit=limit,offset=offset,fields=fields,metadata=True,filters=filters,sort=sort)

    def _search_page(self, term, *, limit=20, offset=0, fields=None, metadata=False, filters=(), sort=()):
        if not isinstance(term, str) or not term.strip() or len(term.encode()) > 1024:
            raise ValueError("Invalid search query")
        if type(limit) is not int or not 1 <= limit <= 100 or type(offset) is not int or not 0 <= offset <= 10000:
            raise ValueError("Invalid pagination")
        selected=self.fields
        if fields is not None:
            if not isinstance(fields,(list,tuple)) or not 1<=len(fields)<=64 or any(not isinstance(field,str) or field not in self.fields for field in fields) or len(set(fields))!=len(fields) or "id" not in fields:
                raise ValueError("Invalid search field selection")
            selected=frozenset(fields)
        from .scout_query_options import query_options
        options=query_options(getattr(self,"filterable",()),getattr(self,"sortable",()),filters=filters,sort=sort)
        result = self._call("POST", f"/indexes/{self.index}/search", json={"q": term,
            "limit": limit, "offset": offset, "attributesToRetrieve": sorted(selected),**options})
        hits = result.get("hits")
        if not isinstance(hits, list) or len(hits) > limit or any(not isinstance(row, dict) for row in hits):
            raise ValueError("Invalid search results")
        identities=set()
        for row in hits:
            identity=_key(row.get("id"))
            if identity in identities:raise ValueError("Duplicate search hit identity")
            identities.add(identity)
        projected=[{field:row[field] for field in selected if field in row} for row in hits]
        if not metadata:return {"hits":projected}
        total=result.get("estimatedTotalHits")
        if type(total) is not int or total<0:raise ValueError("Invalid search total")
        return {"hits":projected,"limit":limit,"offset":offset,"estimated_total":total}

    def task(self, uid):
        if type(uid) is not int or not 0<=uid<2**63:
            raise ValueError("Invalid task identifier")
        result = self._call("GET", f"/tasks/{uid}")
        returned_uid=result.get("uid")
        if returned_uid is not None and (type(returned_uid) is not int or returned_uid!=uid):
            raise ValueError("Invalid returned task identity")
        if result.get("indexUid") != self.index:
            raise PermissionError("Task belongs to another index")
        status=result.get("status")
        if status not in ("enqueued","processing","succeeded","failed","canceled"):
            raise ValueError("Invalid search task status")
        return status


    def wait_task(self,uid,*,timeout=10,interval=.2):
        """Poll the configured index task until it terminates or the poll budget expires."""
        if type(timeout) not in (int,float) or not 0<timeout<=60 or type(interval) not in (int,float) or not .01<=interval<=5:
            raise ValueError("Invalid task polling budget")
        deadline=time.monotonic()+timeout
        while True:
            status=self.task(uid)
            if status in ("succeeded","failed","canceled"):return status
            remaining=deadline-time.monotonic()
            if remaining<=0:raise TimeoutError("Search task still pending")
            time.sleep(min(interval,remaining))

    def get_documents(self,identities,*,fields=None):
        if not isinstance(identities,(tuple,list)) or not 1<=len(identities)<=100: raise ValueError('Invalid document selection')
        ids=tuple(map(_key,identities))
        if len(set(ids))!=len(ids): raise ValueError('Duplicate identities')
        return {i:self.get_document(i,fields=fields) for i in ids}

    def search_ids(self,term,*,limit=20,offset=0,filters=(),sort=()):
        return tuple(_key(row['id']) for row in self.search(term,limit=limit,offset=offset,fields=['id'],filters=filters,sort=sort))

    def search_first(self,term,*,fields=None,filters=(),sort=()):
        return next(iter(self.search(term,limit=1,fields=fields,filters=filters,sort=sort)),None)

    def search_count_estimate(self,term,*,filters=()):
        return self.search_page(term,limit=1,fields=['id'],filters=filters)['estimated_total']

    def search_exists(self,term,*,filters=()):
        return self.search_first(term,fields=['id'],filters=filters) is not None

    def search_batches(self,terms,*,limit=20,fields=None,filters=(),sort=()):
        if not isinstance(terms,(list,tuple)) or not 1<=len(terms)<=20 or any(not isinstance(t,str) or not t.strip() or len(t.encode())>1024 for t in terms): raise ValueError('Invalid search batch')
        return tuple(self.search(t,limit=limit,fields=fields,filters=filters,sort=sort) for t in terms)

    def index_document(self,document):
        return self.index_documents([document])

    def index_chunks(self,documents,*,size=100,maximum=1000):
        from itertools import islice
        if type(size) is not int or not 1<=size<=500 or type(maximum) is not int or not 1<=maximum<=10000: raise ValueError('Invalid indexing budget')
        rows=list(islice(documents,maximum+1))
        if len(rows)>maximum: raise ValueError('Too many documents')
        if any(not isinstance(row,dict) or 'id' not in row or set(row)-self.fields for row in rows): raise ValueError('Invalid documents')
        ids=[_key(row['id']) for row in rows]
        if len(set(ids))!=len(ids): raise ValueError('Duplicate document identifiers')
        batches=[rows[i:i+size] for i in range(0,len(rows),size)]
        if any(len(json.dumps(b,allow_nan=False).encode())>1048576 for b in batches): raise ValueError('Index batch too large')
        return tuple(self.index_documents(b) for b in batches)

    def delete_chunks(self,identities,*,size=100,maximum=1000):
        from itertools import islice
        if type(size) is not int or not 1<=size<=500 or type(maximum) is not int or not 1<=maximum<=10000: raise ValueError('Invalid delete budget')
        ids=tuple(map(_key,islice(identities,maximum+1)))
        if len(ids)>maximum or len(set(ids))!=len(ids): raise ValueError('Invalid delete selection')
        return tuple(self.delete_documents(ids[i:i+size]) for i in range(0,len(ids),size))

    def wait_success(self,uid,**options):
        status=self.wait_task(uid,**options)
        if status!='succeeded': raise RuntimeError('Search task did not succeed')
        return True
