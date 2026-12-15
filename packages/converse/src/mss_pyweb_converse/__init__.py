"""Public companion interface backed by the matching core framework."""
from pyweb.converse import telegram_router, agent_reply_handler
__all__ = ["telegram_router","agent_reply_handler"]
from pyweb.converse_slack import slack_router, slack_reply_handler
__all__ += ["slack_router","slack_reply_handler"]
