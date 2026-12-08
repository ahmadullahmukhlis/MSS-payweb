from pyweb.database import Database
from pyweb.database_connection_readiness_matrix import check_connections
def test_matrix():
    class Registry:
        def connection(self,name):return {"primary":Database("sqlite://")}[name]
    assert check_connections(Registry(),names=["primary","missing"])=={"ready":False,"connections":{"primary":True,"missing":False}}
