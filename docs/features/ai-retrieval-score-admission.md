# Add ai retrieval score admission

Module: `pyweb.ai_retrieval_score_threshold`.

- `score_band(hits,minimum,maximum,*,limit=100)`
- `score_margin(hits,*,limit=100)`
- `score_gap_filter(hits,*,gap,limit=100)`
- `score_threshold_plan(hits,threshold,*,minimum=1,limit=100)`
- `score_threshold_require(hits,threshold,*,minimum=1,limit=100)`
- `score_histogram(hits,boundaries,*,limit=100)`
- `score_rank_authorized(hits,*,actor,authorize,threshold=-1,limit=100)`
- `score_context_budget(hits,*,threshold=-1,max_bytes=32768,limit=100)`
- `score_selection_delta(before,after,*,limit=100)`
- `score_search_context(index,vector,*,actor,authorize,threshold=.5,limit=5,max_bytes=32768)`

Regression tests provide usage examples. CI execution pending.
