# Add ai diverse retrieval planning

API module: `pyweb.ai_retrieval_document_diversity`.

- `document_counts(hits,*,maximum=1000)`
- `document_coverage(hits,**limits)`
- `diversity_ratio(hits,**limits)`
- `document_best_hits(hits,*,maximum=1000,threshold=-1)`
- `diverse_authorized(hits,*,actor,authorize,limit=5,per_document=1,threshold=-1,maximum=1000)`
- `diverse_report(hits,**options)`
- `require_document_coverage(hits,minimum,**options)`
- `document_quota_remaining(hits,per_document)`
- `document_selection_changes(before,after)`
- `diverse_context(hits,*,max_bytes=65536,**options)`

See regression tests for usage. CI execution pending.
