from __future__ import annotations

import logging
from typing import Any, TYPE_CHECKING
from collections.abc import Iterable, Callable, Awaitable

from aiogram import Bot, BaseMiddleware
from aiogram.types import Update, TelegramObject
from aiogram.dispatcher.middlewares.user_context import EventContext
if TYPE_CHECKING:
    from redis.asyncio import Redis

from . import updates
from .window import Window
from .actions import Context
from .storage import ThrottlingStorage, SetWindowResult


logger = logging.getLogger(__name__)


class ThrottlingMiddleware(BaseMiddleware):
    def __init__(
        self,
        windows: Iterable[Window] = (
            Window(
                name='window1',
                size=1,
                limit=3
            ),
            Window(
                name='window2',
                size=10,
                limit=8
            )
        ),
        bypass_user_ids: Iterable[int] | None = None,
        redis: Redis | None = None,
        updates_to_throttle: Iterable[type[updates.ATMUpdate]] = (
            updates.ATMMessage,
            updates.ATMEditedMessage,
            updates.ATMCallbackQuery,
            updates.ATMWidgetQuery
        )
    ):
        """Throttle incoming updates per user using one or more windows.
        
        Must be instantiated inside a running event loop: the dict-based
        storage starts a background cleanup task on creation.
        
        Args:
            windows: Windows to check every update against, in order.
                An update is dropped as soon as any window throttles it.
                Window names must be unique.
            bypass_user_ids: Telegram IDs of users that are never throttled.
            redis: Async Redis client to store throttling state in. If not
                given, an in-memory dict is used.
            updates_to_throttle: Update types to throttle. Updates of other
                types pass through untouched. Messages that are part of
                an album (media group) are never throttled.
        
        Raises:
            ValueError: If two or more windows have the same name.
        """
        self.throttling_storage = ThrottlingStorage(redis)
        self.windows = tuple(windows)
        self.bypass_user_ids = frozenset(bypass_user_ids or ())
        self.updates_to_throttle = frozenset(updates_to_throttle)
        
        if len({window.name for window in self.windows}) != len(self.windows):
            raise ValueError("Window names must be unique")
    
    
    async def __call__(
        self,
        handler: Callable[[TelegramObject, dict[str, Any]], Awaitable[Any]],
        event: TelegramObject,
        data: dict[str, Any]
    ):
        bot: Bot | None = data.get('bot')
        if not isinstance(event, Update) or bot is None:
            return await handler(event, data)
        
        user_id = self.get_user_tg_id_from_update(event)
        if (
            user_id is None
            or user_id in self.bypass_user_ids
        ):
            return await handler(event, data)
        
        for window in self.windows:
            result = await self.throttling_storage.set_window(
                window=window,
                bot_id=bot.id,
                user_tg_id=user_id
            )
            
            if result == SetWindowResult.MUTE and window.action is not None:
                await window.action.perform_action(context=Context(
                    bot=bot,
                    update=event,
                    event_context=data.get('event_context') or EventContext()
                ))
                logger.debug(f"Throttle action completed for window {window.name}")
            
            if result in (SetWindowResult.BLOCK, SetWindowResult.MUTE):
                return
        
        logger.debug("Update goes further")
        return await handler(event, data)
    
    
    def get_user_tg_id_from_update(self, event: Update) -> int | None:
        if event.message:
            # Do not throttle albums
            if event.message.media_group_id is not None:
                return None
            if event.message.from_user is None:
                return None
            update = updates.ATMMessage(event.message.from_user.id)
        elif event.edited_message:
            if event.edited_message.from_user is None:
                return None
            update = updates.ATMEditedMessage(
                event.edited_message.from_user.id
            )
        elif event.guest_message:
            if event.guest_message.from_user is None:
                return None
            update = updates.ATMGuestMessage(
                event.guest_message.from_user.id
            )
        elif event.message_reaction:
            user = event.message_reaction.user
            if user is None:
                return None
            update = updates.ATMMessageReaction(user.id)
        elif event.callback_query:
            update = updates.ATMCallbackQuery(
                event.callback_query.from_user.id
            )
        elif event.widget_query:
            update = updates.ATMWidgetQuery(
                event.widget_query.from_user.id
            )
        elif event.shared_widget_query:
            update = updates.ATMSharedWidgetQuery(
                event.shared_widget_query.from_user.id
            )
        elif event.poll_answer:
            user = event.poll_answer.user
            if user is None:
                return None
            update = updates.ATMPollAnswer(user.id)
        elif event.chosen_inline_result:
            update = updates.ATMChosenInlineResult(
                event.chosen_inline_result.from_user.id
            )
        elif event.chat_join_request:
            update = updates.ATMChatJoinRequest(
                event.chat_join_request.from_user.id
            )
        elif event.business_message:
            if event.business_message.from_user is None:
                return None
            update = updates.ATMBusinessMessage(
                event.business_message.from_user.id
            )
        elif event.edited_business_message:
            if event.edited_business_message.from_user is None:
                return None
            update = updates.ATMEditedBusinessMessage(
                event.edited_business_message.from_user.id
            )
        else:
            return None
        
        if type(update) not in self.updates_to_throttle:
            return None
        
        return update.user_id