from __future__ import annotations

import logging
from typing import Any, TYPE_CHECKING
from collections.abc import Callable, Awaitable

from aiogram import BaseMiddleware
from aiogram.types import Update, TelegramObject
if TYPE_CHECKING:
    from redis.asyncio import Redis

from .schemas import throttle_schemas
from .services.throttling_service import ThrottlingService


logger = logging.getLogger(__name__)


class ThrottlingMiddleware(BaseMiddleware):
    def __init__(
        self,
        window1_size: int = 1, window1_limit: int = 3,
        window2_size: int = 10, window2_limit: int = 8,
        redis: Redis | None = None,
        action_on_limit_hit: Callable[..., Awaitable[object]] | None = None,
        updates_to_throttle: tuple[type[throttle_schemas.ATMUpdate], ...] = (
            throttle_schemas.ATMMessage,
            throttle_schemas.ATMEditedMessage,
            throttle_schemas.ATMCallbackQuery,
            throttle_schemas.ATMWidgetQuery
        ),
        *args: Any, **kwargs: Any
    ):
        self.throttling_service = ThrottlingService(redis)
        self.window1_size = window1_size
        self.window1_limit = window1_limit
        self.window2_size = window2_size
        self.window2_limit = window2_limit
        self.action_on_limit_hit = action_on_limit_hit
        self.updates_to_throttle = updates_to_throttle
        self.args = args
        self.kwargs = kwargs
    
    
    async def __call__(
        self,
        handler: Callable[[TelegramObject, dict[str, Any]], Awaitable[Any]],
        event: TelegramObject,
        data: dict[str, Any]
    ):
        if not isinstance(event, Update):
            return await handler(event, data)
        
        user_id = self.get_user_tg_id_from_update(event)
        if user_id is None:
            return await handler(event, data)
        
        result1 = await self.throttling_service.set_window(
            name='window1',
            window_size=self.window1_size,
            window_limit=self.window1_limit,
            user_tg_id=user_id
        )
        if not result1:
            return
        
        result2 = await self.throttling_service.set_window(
            *self.args,
            name='window2',
            window_size=self.window2_size,
            window_limit=self.window2_limit,
            user_tg_id=user_id,
            action_on_limit_hit=self.action_on_limit_hit,
            **self.kwargs
        )
        if not result2:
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
            update = throttle_schemas.ATMMessage(event.message.from_user.id)
        elif event.edited_message:
            if event.edited_message.from_user is None:
                return None
            update = throttle_schemas.ATMEditedMessage(
                event.edited_message.from_user.id
            )
        elif event.guest_message:
            if event.guest_message.from_user is None:
                return None
            update = throttle_schemas.ATMGuestMessage(
                event.guest_message.from_user.id
            )
        elif event.message_reaction:
            user = event.message_reaction.user
            if user is None:
                return None
            update = throttle_schemas.ATMMessageReaction(user.id)
        elif event.callback_query:
            update = throttle_schemas.ATMCallbackQuery(
                event.callback_query.from_user.id
            )
        elif event.widget_query:
            update = throttle_schemas.ATMWidgetQuery(
                event.widget_query.from_user.id
            )
        elif event.shared_widget_query:
            update = throttle_schemas.ATMSharedWidgetQuery(
                event.shared_widget_query.from_user.id
            )
        elif event.poll_answer:
            user = event.poll_answer.user
            if user is None:
                return None
            update = throttle_schemas.ATMPollAnswer(user.id)
        elif event.chosen_inline_result:
            update = throttle_schemas.ATMChosenInlineResult(
                event.chosen_inline_result.from_user.id
            )
        elif event.chat_join_request:
            update = throttle_schemas.ATMChatJoinRequest(
                event.chat_join_request.from_user.id
            )
        elif event.business_message:
            if event.business_message.from_user is None:
                return None
            update = throttle_schemas.ATMBusinessMessage(
                event.business_message.from_user.id
            )
        elif event.edited_business_message:
            if event.edited_business_message.from_user is None:
                return None
            update = throttle_schemas.ATMEditedBusinessMessage(
                event.edited_business_message.from_user.id
            )
        else:
            return None
        
        if type(update) not in self.updates_to_throttle:
            return None
        
        return update.user_id