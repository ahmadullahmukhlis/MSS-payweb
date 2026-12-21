# Add testing httpx query scenarios

Module: `pyweb.testing_httpx_exact_query_contract`.

- `query_request(method,path,query=(),*,status=200)`
- `query_request_from_url(method,url,*,status=200)`
- `query_contract_remaining(transport)`
- `query_contract_progress(transport)`
- `query_contract_next(transport)`
- `query_contract_reset(transport)`
- `query_contract_assert_consumed(transport,count)`
- `query_contract_client(expected,*,base_url='http://test')`
- `query_contract_run(expected,callback)`
- `query_request_document(row)`

Regression tests provide usage examples. CI execution pending.
