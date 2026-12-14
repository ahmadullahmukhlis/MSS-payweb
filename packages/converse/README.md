# MSS PyWeb Converse

Authenticated Telegram message intake and agent reply dispatch.

Build with `python -m build packages/converse` and install the resulting wheel alongside the matching core wheel. Import `telegram_router`, `agent_reply_handler` from `mss_pyweb_converse`.

Use telegram_router with a strong webhook secret, registered queue handler and trusted private-chat-to-principal mapping. Apply inbox and queue migrations. Supply a reviewed send adapter; queue retries can repeat replies, so outgoing idempotency remains application-owned. Other messaging providers and unified conversation history remain open.

This is an independent alpha implementation, not a claim of full Laravel parity or a published PyPI package. CI and live integration verification are required.
