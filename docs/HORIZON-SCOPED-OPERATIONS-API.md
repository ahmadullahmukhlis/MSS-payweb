# Expose scoped Horizon worker history and job backlog HTTP reports

Mount reports_router(queue, authenticated_dependency, authorize). The policy receives principal, operation and worker/job identifier. Every selected job name must be permitted. Reports are metadata-only; worker history requires its schema migration. This router does not change job state.
