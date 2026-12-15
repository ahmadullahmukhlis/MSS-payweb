# Implement Laravel-style where_month and where_day ORM filters

Query.where_month(column, month) and Query.where_day(column, day) compose calendar filters with existing ORM predicates, using SQLAlchemy dialect-aware extraction. Month is 1–12 and day is 1–31.
