# Add ai cost budget admission

Module: `pyweb.ai_completion_cost_estimate`.

- `price_catalog(prices)`
- `price_documents(prices)`
- `price_from_documents(rows)`
- `price_changes(previous,current)`
- `estimate_token_budget(model,input_tokens,output_tokens,prices)`
- `estimate_max_output_tokens(model,input_tokens,prices,*,budget,maximum=1000000)`
- `cost_budget_report(usages,prices,*,budget,maximum=1000)`
- `cost_budget_require(usages,prices,*,budget,maximum=1000)`
- `cost_estimate_compare(model,input_tokens,output_tokens,prices)`
- `cost_quote(model,input_tokens,output_tokens,prices,*,budget)`

Regression tests provide usage examples. CI execution pending.
