from abc import ABC, abstractmethod

from aiogram import Bot
from aiogram.types import Update, InputRichMessage
from aiogram.dispatcher.middlewares.user_context import EventContext


class Context:
    def __init__(self, bot: Bot, update: Update, event_context: EventContext):
        self.bot = bot
        self.update = update
        self.event_context = event_context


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
        ec = context.event_context
        chat_id = ec.chat_id or ec.user_id
        if chat_id is None:
            return
        
        if self.message is not None:
            await context.bot.send_message(
                chat_id=chat_id,
                message_thread_id=ec.thread_id,
                business_connection_id=ec.business_connection_id,
                text=self.message,
            )
        elif self.rich_message is not None:
            await context.bot.send_rich_message(
                chat_id=chat_id,
                message_thread_id=ec.thread_id,
                business_connection_id=ec.business_connection_id,
                rich_message=self.rich_message,
            )