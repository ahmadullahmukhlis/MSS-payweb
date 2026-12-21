# Add queue graph execution plan

API: `pyweb.queue_job_dependency_graph`.

- `execution_states(graph,*,completed=(),running=(),failed=())`
- `execution_counts(graph,**state)`
- `dispatch_candidates(graph,*,capacity,completed=(),running=(),failed=())`
- `critical_path(graph,durations)`
- `job_depths(graph)`
- `job_subgraph(graph,targets)`
- `job_graph_changes(before,after)`
- `append_job(graph,name,dependencies=())`
- `remove_terminal_job(graph,name)`
- `graph_completion_report(graph,**state)`

Usage examples in regression tests. CI not verified.
