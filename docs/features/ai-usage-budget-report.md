# Add ai usage budget report

API module: `pyweb.ai_usage_model_aggregation`.

- `usage_totals(results,**limits)`
- `usage_model_names(results,**limits)`
- `usage_by_model(results,model,**limits)`
- `usage_top_models(results,*,limit=10,**limits)`
- `usage_output_ratio(results,**limits)`
- `usage_budget_remaining(results,*,budget,**limits)`
- `usage_budget_status(results,*,budget,**limits)`
- `usage_model_budget_status(results,budgets,**limits)`
- `usage_average_per_call(results,**limits)`
- `usage_json_report(results,**limits)`

See regression tests for usage. CI execution pending.
