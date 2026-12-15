# Add explicit dependency binding removal with scoped cache invalidation

Container.unbind removes the binding and instance atomically under the lock, clears the current scope cache, and refuses removal while that dependency is being resolved.
