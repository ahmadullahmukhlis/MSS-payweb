def pluck(session, statement, value_column, *, key_column=None, maximum=10000, duplicates='error'):
    if duplicates not in ('error','first','last'):raise ValueError('Invalid duplicate policy')
    if type(maximum) is not int or not 1<=maximum<=100000:
        raise ValueError("Invalid maximum")
    columns=(value_column,) if key_column is None else (key_column,value_column)
    query=statement.with_only_columns(*columns,maintain_column_froms=True)
    result=session.execute(query)
    try:
        rows=result.fetchmany(maximum+1)
        if len(rows)>maximum: raise ValueError("Result limit exceeded")
        if key_column is None: return [row[0] for row in rows]
        output={}
        for key,value in rows:
            if key in output:
                if duplicates=="error":raise ValueError("Duplicate key")
                if duplicates=="first":continue
            output[key]=value
        return output
    finally:
        result.close()


def pluck_first(session,statement,value_column,*,default=None):
    rows=pluck(session,statement.limit(1),value_column,maximum=1)
    return rows[0] if rows else default


def pluck_unique(session,statement,value_column,*,maximum=10000):
    return list(dict.fromkeys(pluck(session,statement,value_column,maximum=maximum)))


def pluck_nonnull(session,statement,value_column,*,maximum=10000):
    return pluck(session,statement.where(value_column.is_not(None)),value_column,maximum=maximum)


def pluck_pairs(session,statement,key_column,value_column,*,maximum=10000):
    return list(pluck(session,statement,value_column,key_column=key_column,maximum=maximum).items())


def pluck_transform(session,statement,value_column,callback,*,maximum=10000):
    from .orm_tools import sync_call
    if not callable(callback): raise TypeError('Expected callback')
    return [sync_call(callback,v) for v in pluck(session,statement,value_column,maximum=maximum)]


def pluck_count_values(session,statement,value_column,*,maximum=10000):
    from collections import Counter
    return dict(Counter(pluck(session,statement,value_column,maximum=maximum)))


def _pluck_single(session, statement, value_column, *, allow_empty, default=None):
    # Fetch only two rows: any second row violates the cardinality contract.
    query = statement.with_only_columns(value_column, maintain_column_froms=True)
    result = session.execute(query)
    try:
        rows = result.fetchmany(2)
        if len(rows) > 1 or (not rows and not allow_empty):
            raise LookupError("Expected at most one value" if allow_empty else "Expected one value")
        return rows[0][0] if rows else default
    finally:
        result.close()


def pluck_require_one(session,statement,value_column):
    return _pluck_single(session, statement, value_column, allow_empty=False)


def pluck_optional_one(session, statement, value_column, *, default=None):
    """Return the only matching value, preserving NULL and rejecting duplicates."""
    return _pluck_single(session, statement, value_column, allow_empty=True, default=default)


def pluck_group(session,statement,value_column,key_column,*,maximum=10000):
    if type(maximum) is not int or not 1<=maximum<=100000: raise ValueError('Invalid budget')
    result=session.execute(statement.with_only_columns(key_column,value_column,maintain_column_froms=True));groups={}
    try:
        rows=result.fetchmany(maximum+1)
        if len(rows)>maximum: raise ValueError('Result limit exceeded')
        for key,value in rows: groups.setdefault(key,[]).append(value)
        return groups
    finally: result.close()


def pluck_allowed(session,statement,columns,field,*,allowed,maximum=10000):
    if field not in columns or field not in allowed: raise PermissionError('Projection denied')
    return pluck(session,statement,columns[field],maximum=maximum)


def pluck_report(session,statement,value_column,*,maximum=10000):
    rows=pluck(session,statement,value_column,maximum=maximum)
    return {'values':rows,'count':len(rows),'nulls':sum(v is None for v in rows)}


async def pluck_async(session,statement,value_column,*,key_column=None,maximum=10000,duplicates="error"):
    """Apply existing projection policy through the AsyncSession bridge."""
    from sqlalchemy.ext.asyncio import AsyncSession
    if not isinstance(session,AsyncSession):raise TypeError("Expected AsyncSession")
    return await session.run_sync(lambda sync:pluck(sync,statement,value_column,key_column=key_column,maximum=maximum,duplicates=duplicates))


async def pluck_async_optional_one(session,statement,value_column,*,default=None):
    from sqlalchemy.ext.asyncio import AsyncSession
    if not isinstance(session,AsyncSession):raise TypeError("Expected AsyncSession")
    return await session.run_sync(lambda sync:pluck_optional_one(sync,statement,value_column,default=default))
