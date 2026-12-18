from abc import ABC, abstractmethod

from aiogram import Bot
from aiogram.types import InputRichMessage


class Context:
    def __init__(self, bot: Bot, user_tg_id: int):
        self.bot = bot
        self.user_tg_id = user_tg_id


class BaseAction(ABC):
    """Base class for actions performed when a user gets muted.
    
    Subclass it and implement `perform_action`, then pass an instance
    to `Window(action=...)`.
    """
    @abstractmethod
    async def perform_action(self, context: Context):
        """Perform the action.

        Called once per mute, when the user exceeds the window's limit.

        Args:
            context: Information about the muted user.
        """


class SendMessageAction(BaseAction):
    def __init__(
        self, message: str | None = None,
        rich_message: InputRichMessage | None = None
    ):
        self.message = message
        self.rich_message = rich_message
        if message is None and rich_message is None:
            raise ValueError(
                "Either 'message' or 'rich_message' must be provided"
            )
    
    
    async def perform_action(
        self, context: Context
    ):
        if self.message is not None:
            await context.bot.send_message(
                chat_id=context.user_tg_id,
                text=self.message,
            )
        elif self.rich_message is not None:
            await context.bot.send_rich_message(
                chat_id=context.user_tg_id,
                rich_message=self.rich_message
            )