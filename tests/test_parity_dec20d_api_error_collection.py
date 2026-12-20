from pyweb.api_error_collection import FieldError,error_documents
def test_error_documents():
    item=FieldError("email","required","Required")
    assert error_documents([item,item])==[{"field":"email","code":"required","message":"Required"}]
    assert error_documents([])==[]
