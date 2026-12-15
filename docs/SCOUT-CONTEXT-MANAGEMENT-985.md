# Support context-managed Scout transport lifecycle

MeiliEngine can be used as a context manager; it invokes its existing close method on normal and exceptional exit, preserving the transport's ownership semantics.
