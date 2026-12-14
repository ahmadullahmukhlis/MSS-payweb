# Add nested-object live validation previews with shared schemas

NestedLiveForm uses the existing NestedValidator and LiveForm HTTP preview protocol. Select a top-level object or array group, such as items, to preview its complete subtree. Returned validation errors preserve indexed paths. Final submissions use the complete root schema. Individual nested-path selection, file previews and cross-tree dependency rules remain outside this implementation.
