from fastapi import FastAPI
from pyweb.frontend_api_contract_breaking_diff import removed_operations
def test_diff():
    old=FastAPI()
    new=FastAPI()
    @old.get("/items",operation_id="listItems")
    def index():return []
    @old.post("/items",operation_id="createItem")
    def create():return {}
    @new.get("/items",operation_id="getItems")
    def updated():return []
    assert removed_operations(old.openapi(),new.openapi())=={"removed":[{"path":"/items","method":"post"}],"renamed":[{"path":"/items","method":"get","before":"listItems","after":"getItems"}]}
