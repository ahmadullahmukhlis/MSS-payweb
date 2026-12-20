from sqlalchemy import select
def fetch_related(connection,table,foreign_key,identities,*,batch_size=200):
    if type(batch_size) is not int or not 1<=batch_size<=1000: raise ValueError("Invalid batch size")
    keys=tuple(dict.fromkeys(identities))
    if None in keys: raise ValueError("Null identity")
    for start in range(0,len(keys),batch_size):
        result=connection.execute(select(table).where(foreign_key.in_(keys[start:start+batch_size])))
        try:
            yield from result.mappings()
        finally:
            result.close()
