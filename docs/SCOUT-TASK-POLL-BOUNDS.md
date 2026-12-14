# Scout task polling bounds

Task waiting now validates the task identifier and injected timing callbacks. An independent maximum poll count prevents a frozen test or application clock from producing an endless loop. A timeout still means the provider outcome is unknown; reconcile before repeating side effects. HTTP request duration remains governed by the transport timeout.
