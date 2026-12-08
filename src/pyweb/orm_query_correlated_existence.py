def exists_expression(query):
    return query._select().order_by(None).exists()
