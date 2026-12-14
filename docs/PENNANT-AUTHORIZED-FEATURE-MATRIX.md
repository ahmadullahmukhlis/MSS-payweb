# Add bounded policy-scoped feature matrix for multiple subjects

Use feature_matrix for internal operator reports, with explicit feature/subject authorization and trusted principal resolution. All cells are authorized before resolving any principal. At most 50 subjects and 20 features are evaluated in one persisted override query. Existing feature names share assignment storage; namespaces only affect rollout bucketing.
