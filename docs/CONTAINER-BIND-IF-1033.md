# Support conditional service registration without replacing existing bindings

Container.bind_if conditionally registers a default under the same lock as other container mutations. Existing instances and factories are preserved.
