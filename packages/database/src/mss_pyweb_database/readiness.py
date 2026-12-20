from pyweb.database_health import health_report
from pyweb.database_schema_required_tables import SchemaContract
from sqlalchemy.exc import SQLAlchemyError

def readiness(db,requirements,*,schema=None):
    """Check connectivity and declared schema without applying migrations."""
    contract=SchemaContract(requirements,schema=schema)
    health=health_report(db.engine)
    if not health["connection"]["ok"]:
        return {"ready":False,"connection":False,"schema_checked":False,"problems":{}}
    try:problems=contract.check(db)
    except SQLAlchemyError:
        return {"ready":False,"connection":True,"schema_checked":False,"problems":{}}
    return {"ready":not problems,"connection":True,"schema_checked":True,"problems":problems}
