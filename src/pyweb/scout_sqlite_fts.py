import sqlite3
from contextlib import contextmanager
from secrets import token_hex
import re
from dataclasses import dataclass

def search_identity(value):
    if not isinstance(value,str) or not re.fullmatch(r"[A-Za-z0-9_.:-]{1,160}",value):raise ValueError("Invalid search identity")
    return value

def search_text(value,maximum=65536):
    if not isinstance(value,str) or len(value.encode())>maximum or "\x00" in value:raise ValueError("Invalid search text")
    return value

def literal_query(value):
    value=search_text(value,1024).strip()
    terms=value.split()
    if not terms or len(terms)>32:raise ValueError("Invalid search query")
    return " AND ".join('"'+t.replace('"','""')+'"' for t in terms)

def search_page(limit,offset):
    if type(limit) is not int or not 1<=limit<=100 or type(offset) is not int or not 0<=offset<=100000:raise ValueError("Invalid search page")
    return limit,offset

class SQLiteSearch:
    """One trusted database per search authorization boundary. Caller owns transaction."""
    def __init__(self,connection):
        if not isinstance(connection,sqlite3.Connection):raise TypeError("SQLite connection required")
        self.connection=connection
    def install(self):
        self.connection.execute("CREATE VIRTUAL TABLE IF NOT EXISTS pyweb_fts_documents USING fts5(identity UNINDEXED, title, body)")
    @contextmanager
    def _write_scope(self):
        # SQLite releases an outermost savepoint by committing it. Ensure the
        # caller retains the transaction, even on an otherwise idle connection.
        if not self.connection.in_transaction:
            self.connection.execute("BEGIN")
        name="pyweb_fts_"+token_hex(12)
        self.connection.execute("SAVEPOINT "+name)
        try:
            yield
        except BaseException:
            self.connection.execute("ROLLBACK TO "+name)
            self.connection.execute("RELEASE "+name)
            raise
        else:
            self.connection.execute("RELEASE "+name)

    def _index_validated(self,identity,title,body):
        self.delete(identity)
        self.connection.execute("INSERT INTO pyweb_fts_documents(identity,title,body) VALUES (?,?,?)",
                                (identity,title,body))

    def index(self,identity,title,body):
        row=(search_identity(identity),search_text(title),search_text(body))
        with self._write_scope():
            self._index_validated(*row)

    def index_many(self,rows):
        if not isinstance(rows,(list,tuple)) or len(rows)>500:
            raise ValueError("Invalid batch")
        validated=[(search_identity(i),search_text(t),search_text(b)) for i,t,b in rows]
        if len({r[0] for r in validated})!=len(validated) or sum(len(t.encode())+len(b.encode()) for _,t,b in validated)>1048576:
            raise ValueError("Invalid batch budget")
        if not validated:return
        with self._write_scope():
            for row in validated:self._index_validated(*row)
    def delete(self,identity):
        return self.connection.execute("DELETE FROM pyweb_fts_documents WHERE identity=?",(search_identity(identity),)).rowcount
    def search(self,query,*,limit=20,offset=0):
        limit,offset=search_page(limit,offset)
        rows=self.connection.execute("SELECT identity,title,bm25(pyweb_fts_documents) AS score FROM pyweb_fts_documents WHERE pyweb_fts_documents MATCH ? ORDER BY score,identity LIMIT ? OFFSET ?",(literal_query(query),limit,offset))
        return tuple({"id":i,"title":t,"score":s} for i,t,s in rows)
    def count(self,query=None):
        if query is None:return self.connection.execute("SELECT count(*) FROM pyweb_fts_documents").fetchone()[0]
        return self.connection.execute("SELECT count(*) FROM pyweb_fts_documents WHERE pyweb_fts_documents MATCH ?",(literal_query(query),)).fetchone()[0]


    def get_document(self,identity):
        rows=self.connection.execute("SELECT identity,title,body FROM pyweb_fts_documents WHERE identity=? LIMIT 2",
                                     (search_identity(identity),)).fetchall()
        if len(rows)>1:
            raise ValueError("Duplicate indexed document")
        return dict(zip(("id","title","body"),rows[0])) if rows else None

    def documents(self,*,after="",limit=100):
        if after!="":
            search_identity(after)
        search_page(limit,0)
        rows=self.connection.execute("SELECT identity,title FROM pyweb_fts_documents WHERE identity>? ORDER BY identity LIMIT ?",
                                     (after,limit+1)).fetchall()
        if len({r[0] for r in rows})!=len(rows):
            raise ValueError("Duplicate indexed document")
        return {"data":tuple({"id":i,"title":t} for i,t in rows[:limit]),
                "next_after":rows[limit-1][0] if len(rows)>limit else None}

    def delete_many(self,identities,*,require_all=False):
        if type(require_all) is not bool or not isinstance(identities,(tuple,list)) or not 1<=len(identities)<=500:
            raise ValueError("Invalid delete inventory")
        keys=tuple(search_identity(i) for i in identities)
        if len(set(keys))!=len(keys):
            raise ValueError("Duplicate delete identity")
        placeholders=",".join("?" for _ in keys)
        with self._write_scope():
            found=self.connection.execute("SELECT identity FROM pyweb_fts_documents WHERE identity IN ("+placeholders+")",keys).fetchall()
            present={r[0] for r in found}
            if len(present)!=len(found):
                raise ValueError("Duplicate indexed document")
            if require_all and len(present)!=len(keys):
                raise LookupError("Document unavailable")
            deleted=self.connection.execute("DELETE FROM pyweb_fts_documents WHERE identity IN ("+placeholders+")",keys).rowcount
            if deleted!=len(present):
                raise RuntimeError("Document inventory changed")
        return {"deleted":deleted,"missing":tuple(k for k in keys if k not in present)}

    def search_snippets(self,query,*,limit=20,offset=0,tokens=24):
        """Return plain-text snippets, not trusted HTML."""
        limit,offset=search_page(limit,offset)
        if type(tokens) is not int or not 1<=tokens<=64:
            raise ValueError("Invalid snippet budget")
        rows=self.connection.execute(
            "SELECT identity,title,bm25(pyweb_fts_documents),snippet(pyweb_fts_documents,2,'','','…',?) "
            "FROM pyweb_fts_documents WHERE pyweb_fts_documents MATCH ? ORDER BY 3,identity LIMIT ? OFFSET ?",
            (tokens,literal_query(query),limit,offset))
        return tuple({"id":i,"title":t,"score":s,"snippet":v} for i,t,s,v in rows)
