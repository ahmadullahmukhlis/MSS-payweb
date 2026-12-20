from sqlalchemy import and_,or_

def apply_keyset(statement, columns, position, *, descending=False, limit=50):
    columns=tuple(columns)
    position=tuple(position)
    if not columns or len(columns)!=len(position) or any(v is None for v in position) or type(descending) is not bool or type(limit) is not int or not 1<=limit<=1000:
        raise ValueError("Invalid keyset")
    terms=[]
    for i,column in enumerate(columns):
        comparison=column<position[i] if descending else column>position[i]
        terms.append(and_(*(columns[j]==position[j] for j in range(i)),comparison))
    return statement.where(or_(*terms)).order_by(None).order_by(*(c.desc() if descending else c.asc() for c in columns)).limit(limit)
