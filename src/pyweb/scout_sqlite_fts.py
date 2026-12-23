import sqlite3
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
    def index(self,identity,title,body):
        identity=search_identity(identity);title=search_text(title);body=search_text(body)
        self.delete(identity)
        self.connection.execute("INSERT INTO pyweb_fts_documents(identity,title,body) VALUES (?,?,?)",(identity,title,body))
    def index_many(self,rows):
        if not isinstance(rows,(list,tuple)) or len(rows)>500:raise ValueError("Invalid batch")
        validated=[(search_identity(i),search_text(t),search_text(b)) for i,t,b in rows]
        if len({r[0] for r in validated})!=len(validated) or sum(len(t.encode())+len(b.encode()) for _,t,b in validated)>1048576:raise ValueError("Invalid batch budget")
        self.connection.execute("SAVEPOINT pyweb_fts_batch")
        try:
            for row in validated:self.index(*row)
        except BaseException:
            self.connection.execute("ROLLBACK TO pyweb_fts_batch")
            self.connection.execute("RELEASE pyweb_fts_batch")
            raise
        self.connection.execute("RELEASE pyweb_fts_batch")
    def delete(self,identity):
        return self.connection.execute("DELETE FROM pyweb_fts_documents WHERE identity=?",(search_identity(identity),)).rowcount
    def search(self,query,*,limit=20,offset=0):
        limit,offset=search_page(limit,offset)
        rows=self.connection.execute("SELECT identity,title,bm25(pyweb_fts_documents) AS score FROM pyweb_fts_documents WHERE pyweb_fts_documents MATCH ? ORDER BY score,identity LIMIT ? OFFSET ?",(literal_query(query),limit,offset))
        return tuple({"id":i,"title":t,"score":s} for i,t,s in rows)
    def count(self,query=None):
        if query is None:return self.connection.execute("SELECT count(*) FROM pyweb_fts_documents").fetchone()[0]
        return self.connection.execute("SELECT count(*) FROM pyweb_fts_documents WHERE pyweb_fts_documents MATCH ?",(literal_query(query),)).fetchone()[0]
