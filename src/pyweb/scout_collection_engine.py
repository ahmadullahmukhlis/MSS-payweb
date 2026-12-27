"""Small, process-local Scout driver for development and single-worker use.

This index is not durable or shared across workers. One instance must represent
one trusted security boundary; always hydrate candidates through a database policy.
"""
from threading import RLock
import unicodedata

from .scout import _key
from .storage_atomic_json_document import document_bytes, document_decode


class CollectionEngine:
    def __init__(self,index,*,fields,searchable,max_documents=10000,max_bytes=16777216):
        self.index=_key(index)
        def inventory(values):
            if not isinstance(values,(tuple,list)) or not 1<=len(values)<=64:
                raise ValueError("Invalid field selection")
            names=tuple(_key(v) for v in values)
            if len(set(names))!=len(names):
                raise ValueError("Duplicate field")
            return names
        self.fields=frozenset(inventory(fields))
        self.searchable=inventory(searchable)
        if "id" not in self.fields or not set(self.searchable)<=self.fields:
            raise ValueError("Expected id and configured searchable fields")
        if (type(max_documents) is not int or not 1<=max_documents<=100000
                or type(max_bytes) is not int or not 1<=max_bytes<=67108864):
            raise ValueError("Invalid index budget")
        self.max_documents,self.max_bytes=max_documents,max_bytes
        self._rows={}
        self._bytes=0
        self._task_id=0
        self._lock=RLock()

    def _selection(self,fields):
        if fields is None:
            return self.fields
        if (not isinstance(fields,(tuple,list)) or not 1<=len(fields)<=64
                or any(not isinstance(k,str) or k not in self.fields for k in fields)
                or len(set(fields))!=len(fields) or "id" not in fields):
            raise ValueError("Invalid field projection")
        return tuple(fields)

    def _prepare(self,documents):
        if not isinstance(documents,(tuple,list)) or not 1<=len(documents)<=500:
            raise ValueError("Invalid index batch")
        result={}
        total=0
        for row in documents:
            if not isinstance(row,dict) or "id" not in row or set(row)-self.fields:
                raise ValueError("Unexpected document fields")
            identity=_key(row["id"])
            if identity in result:
                raise ValueError("Duplicate document identity")
            raw=document_bytes(row,maximum=min(65536,self.max_bytes))
            checked=document_decode(raw,maximum=min(65536,self.max_bytes))
            if any(k in checked and not isinstance(checked[k],str) for k in self.searchable):
                raise ValueError("Searchable fields must be strings")
            total+=len(raw)
            if total>min(1048576,self.max_bytes):
                raise ValueError("Index batch exceeds budget")
            result[identity]=raw
        return result

    def _complete(self):
        self._task_id+=1
        return self._task_id

    def index_documents(self,documents):
        prepared=self._prepare(documents)
        with self._lock:
            total=self._bytes+sum(len(raw)-len(self._rows.get(k,b"")) for k,raw in prepared.items())
            if len(self._rows.keys()|prepared.keys())>self.max_documents or total>self.max_bytes:
                raise ValueError("Index capacity exceeded")
            self._rows.update(prepared)
            self._bytes=total
            return self._complete()

    def delete_documents(self,identities):
        if not isinstance(identities,(list,tuple)) or not 1<=len(identities)<=500:
            raise ValueError("Invalid delete batch")
        ids=tuple(_key(v) for v in identities)
        if len(set(ids))!=len(ids):
            raise ValueError("Duplicate document identity")
        with self._lock:
            for identity in ids:
                self._bytes-=len(self._rows.pop(identity,b""))
            return self._complete()

    def delete(self,identity):
        return self.delete_documents([identity])

    def task(self,uid):
        with self._lock:
            if type(uid) is not int or not 1<=uid<=self._task_id:
                raise ValueError("Unknown local task")
            return "succeeded"

    @staticmethod
    def _normalize(value):
        return unicodedata.normalize("NFKC",value).casefold()

    def get_document(self,identity,*,fields=None):
        selected=self._selection(fields)
        with self._lock:
            raw=self._rows[_key(identity)]
        row=document_decode(raw,maximum=65536)
        return {k:row[k] for k in selected if k in row}

    def search_page(self,term,*,limit=20,offset=0,fields=None,filters=None,match='all',revision=None):
        if match not in ('all','any','phrase') or revision is not None and (type(revision) is not int or revision<0):raise ValueError('Invalid matching options')
        if (not isinstance(term,str) or not term.strip() or len(term.encode())>1024
                or type(limit) is not int or not 1<=limit<=100
                or type(offset) is not int or not 0<=offset<=10000):
            raise ValueError("Invalid search query or pagination")
        selected=self._selection(fields)
        filters=self._filters(filters)
        normalized=self._normalize(term)
        terms=(normalized.strip(),) if match=='phrase' else tuple(dict.fromkeys(normalized.split()))
        if not 1<=len(terms)<=32:
            raise ValueError("Invalid search terms")
        with self._lock:
            if revision is not None and revision!=self._task_id:raise RuntimeError('Index revision changed')
            snapshot=tuple(self._rows.items())
        from heapq import nsmallest
        total=0
        def matches():
            nonlocal total
            for identity,raw in snapshot:
                row=document_decode(raw,maximum=65536)
                if any(k not in row or type(row[k]) is not type(v) or row[k]!=v for k,v in filters.items()):
                    continue
                text=[self._normalize(row[k]) for k in self.searchable if k in row]
                predicate=any if match=='any' else all
                if not predicate(any(term in value for value in text) for term in terms):
                    continue
                total+=1
                score=sum(value.count(term) for value in text for term in terms)
                yield (-score,identity)
        ranked=nsmallest(offset+limit,matches())
        inventory=dict(snapshot)
        hits=[]
        for _,identity in ranked[offset:]:
            row=document_decode(inventory[identity],maximum=65536)
            hits.append({k:row[k] for k in selected if k in row})
        return {"hits":hits,"limit":limit,"offset":offset,"estimated_total":total}

    def _filters(self,filters):
        import math
        if filters is None:
            return {}
        if not isinstance(filters,dict) or len(filters)>16:
            raise ValueError("Invalid filters")
        for key,value in filters.items():
            if key not in self.fields or type(value) not in (str,int,float,bool,type(None)):
                raise ValueError("Invalid filter field or value")
            if (type(value) is str and len(value.encode("utf-8"))>4096
                    or type(value) is float and not math.isfinite(value)
                    or type(value) is int and not -(2**63)<=value<2**63):
                raise ValueError("Invalid filter value")
        return dict(filters)

    def search(self,term,*,limit=20,offset=0,fields=None,filters=None,match='all',revision=None):
        return self.search_page(term,limit=limit,offset=offset,fields=fields,filters=filters,match=match,revision=revision)["hits"]

    def statistics(self):
        with self._lock:
            return {"documents":len(self._rows),"bytes":self._bytes}


    def browse(self,*,after="",limit=20,fields=None,filters=None,revision=None):
        """Browse an index in stable ID order, rejecting stale revisions.

        Revision is process-local and is not an authorization credential.
        """
        if (type(limit) is not int or not 1<=limit<=100
                or not isinstance(after,str)
                or revision is not None and (type(revision) is not int or revision<0)):
            raise ValueError("Invalid browse options")
        if after:_key(after)
        selected=self._selection(fields)
        conditions=self._filters(filters)
        with self._lock:
            current=self._task_id
            if revision is not None and revision!=current:
                raise RuntimeError("Index revision changed")
            snapshot=tuple(self._rows.items())
        matches=[]
        for identity,raw in sorted(snapshot):
            if identity<=after:continue
            row=document_decode(raw,maximum=65536)
            if any(k not in row or type(row[k]) is not type(v) or row[k]!=v for k,v in conditions.items()):
                continue
            matches.append((identity,{k:row[k] for k in selected if k in row}))
            if len(matches)>limit:break
        page=matches[:limit]
        return {"data":[row for _,row in page],"revision":current,
                "next_after":page[-1][0] if len(matches)>limit else None}

    def browse_pages(self,*,limit=20,fields=None,filters=None,maximum_pages=100):
        if type(maximum_pages) is not int or not 1<=maximum_pages<=1000:
            raise ValueError("Invalid page budget")
        after="";revision=None
        selected=tuple(sorted(self._selection(fields)))
        conditions=self._filters(filters)
        for _ in range(maximum_pages):
            page=self.browse(after=after,limit=limit,fields=selected,filters=conditions,revision=revision)
            revision=page["revision"]
            yield page
            after=page["next_after"]
            if after is None:return
        raise ValueError("Browse page budget exceeded")

    def collect_documents(self,*,fields=None,filters=None,maximum=1000):
        if type(maximum) is not int or not 1<=maximum<=10000:
            raise ValueError("Invalid document budget")
        result=[]
        for page in self.browse_pages(limit=min(maximum,100),fields=fields,filters=filters):
            if len(result)+len(page["data"])>maximum:
                raise ValueError("Document budget exceeded")
            result.extend(page["data"])
        return result

    def get_documents(self,identities,*,fields=None,require_all=False):
        if (not isinstance(identities,(tuple,list)) or not 1<=len(identities)<=500
                or type(require_all) is not bool):
            raise ValueError("Invalid document inventory")
        ids=tuple(_key(v) for v in identities)
        if len(set(ids))!=len(ids):raise ValueError("Duplicate document identity")
        selected=self._selection(fields)
        with self._lock:
            if require_all and any(k not in self._rows for k in ids):
                raise LookupError("Document unavailable")
            snapshot=tuple((k,self._rows[k]) for k in ids if k in self._rows)
        result={}
        for identity,raw in snapshot:
            row=document_decode(raw,maximum=65536)
            result[identity]={k:row[k] for k in selected if k in row}
        return result


    def mutate_documents(self,*,upserts=(),deletes=(),revision=None,require_existing=False):
        """Apply one bounded mutation under the index lock; revision is process-local."""
        if not isinstance(upserts,(tuple,list)) or not isinstance(deletes,(tuple,list)) or not 1<=len(upserts)+len(deletes)<=500:
            raise ValueError("Invalid mutation batch")
        if revision is not None and (type(revision) is not int or revision<0) or type(require_existing) is not bool:
            raise ValueError("Invalid mutation options")
        prepared=self._prepare(upserts) if upserts else {}
        ids=tuple(_key(v) for v in deletes)
        if len(set(ids))!=len(ids) or set(ids)&prepared.keys():
            raise ValueError("Conflicting mutation identities")
        with self._lock:
            if revision is not None and revision!=self._task_id:
                raise RuntimeError("Index revision changed")
            if require_existing and any(k not in self._rows for k in ids):
                raise LookupError("Document unavailable")
            removed=sum(k in self._rows for k in ids)
            inserted=sum(k not in self._rows for k in prepared)
            total=self._bytes-sum(len(self._rows.get(k,b"")) for k in ids)
            total+=sum(len(raw)-len(self._rows.get(k,b"")) for k,raw in prepared.items())
            if total>self.max_bytes or len(self._rows)-removed+inserted>self.max_documents:
                raise ValueError("Index capacity exceeded")
            for k in ids:self._rows.pop(k,None)
            self._rows.update(prepared)
            self._bytes=total
            return {"revision":self._complete(),"inserted":inserted,"updated":len(prepared)-inserted,"deleted":removed}
