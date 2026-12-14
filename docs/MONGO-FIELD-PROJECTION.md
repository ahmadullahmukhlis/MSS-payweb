# Add authorized allowlisted scalar MongoDB query projections

Use projected_page with a server-authorized field list and an existing tenant-scoped Query. The provider projection reads only the selected fields plus identity and version. Projection is not a substitute for application field permissions. Use the separate NestedDocuments API for nested records.
