# Expose registered dependency inventory without resolving factories

Container.keys returns a lock-protected snapshot of explicit factory and instance keys without invoking factories or exposing their values.
