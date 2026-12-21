# Add event checkpoint processing

Module: `pyweb.event_consumer_checkpoint`.

- `checkpoint_inventory(checkpoints,*,maximum=1000)`
- `checkpoint_lag_report(checkpoints,latest)`
- `checkpoint_low_watermark(checkpoints)`
- `checkpoint_high_watermark(checkpoints)`
- `checkpoint_pending(checkpoint,events,*,maximum=1000)`
- `consume_checkpointed(checkpoint,events,handler,save,*,maximum=1000)`
- `checkpoint_plan(checkpoint,events,*,maximum=1000)`
- `checkpoint_documents(checkpoints)`
- `checkpoint_from_documents(rows)`
- `checkpoint_merge_fleet(previous,current)`

Regression tests provide usage examples. CI execution pending.
