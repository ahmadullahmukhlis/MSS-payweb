import sqlite3
from contextlib import closing

def _quote(name):
    if not isinstance(name,str) or not name or '\x00' in name: raise ValueError('Invalid identifier')
    return '"'+name.replace('"','""')+'"'

def _rows(connection,sql,parameters=()):
    with closing(connection.cursor()) as cursor:
        cursor.row_factory=None
        cursor.execute(sql,parameters)
        return cursor.fetchall()

def schema_tables(connection):
    return [r[0] for r in _rows(connection,"SELECT name FROM sqlite_schema WHERE type='table' AND name NOT LIKE 'sqlite_%' ORDER BY name")]


def schema_views(connection):
    return [r[0] for r in _rows(connection,"SELECT name FROM sqlite_schema WHERE type='view' ORDER BY name")]


def schema_columns(connection,table):
    return [{'name':r[1],'type':r[2],'notnull':bool(r[3]),'default':r[4],'pk':r[5]} for r in _rows(connection,'PRAGMA table_info('+_quote(table)+')')]


def schema_primary_key(connection,table):
    return [c['name'] for c in sorted(schema_columns(connection,table),key=lambda c:c['pk']) if c['pk']]


def schema_indexes(connection,table):
    return [{'name':r[1],'unique':bool(r[2]),'origin':r[3],'partial':bool(r[4])} for r in _rows(connection,'PRAGMA index_list('+_quote(table)+')')]


def schema_index_columns(connection,index):
    return [r[2] for r in _rows(connection,'PRAGMA index_info('+_quote(index)+')')]


def schema_foreign_keys(connection,table):
    return [{'id':r[0],'sequence':r[1],'table':r[2],'from':r[3],'to':r[4],'on_update':r[5],'on_delete':r[6]} for r in _rows(connection,'PRAGMA foreign_key_list('+_quote(table)+')')]


def schema_definition(connection,name):
    rows=_rows(connection,'SELECT sql FROM sqlite_schema WHERE name=?',(name,))
    return rows[0][0] if rows else None


def schema_missing_tables(connection,required):
    return sorted(set(required)-set(schema_tables(connection)))


def schema_snapshot(connection):
    return {t:{'columns':schema_columns(connection,t),'primary_key':schema_primary_key(connection,t),'indexes':schema_indexes(connection,t),'foreign_keys':schema_foreign_keys(connection,t)} for t in schema_tables(connection)}
