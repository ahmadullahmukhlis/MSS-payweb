# Expand console Prompts with searchable choices and bounded progress

SearchPrompts adds case-insensitive named-option filtering and sequential progress reporting using the existing Prompts streams and validation. Progress actions run synchronously and errors propagate without claiming completion. The line-oriented implementation works without a full-screen TUI; keyboard navigation, asynchronous tasks and richer terminal rendering are not included.
