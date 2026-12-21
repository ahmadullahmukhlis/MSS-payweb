# Add ai rank fusion evidence

API module: `pyweb.ai_retrieval_rank_fusion`.

- `ranking_inventory(rankings,*,maximum=1000)`
- `rank_positions(rankings)`
- `rank_source_counts(rankings)`
- `rank_consensus(rankings,*,minimum=2)`
- `fuse_consensus(rankings,*,minimum=2,limit=10,constant=60,weights=None)`
- `rank_overlap(left,right)`
- `rank_pairwise_overlap(rankings)`
- `rank_best_positions(rankings)`
- `fusion_report(rankings,*,limit=10,constant=60,weights=None)`
- `fusion_authorized(rankings,*,actor,authorize,limit=10,constant=60,weights=None)`

See regression tests for usage. CI execution pending.
