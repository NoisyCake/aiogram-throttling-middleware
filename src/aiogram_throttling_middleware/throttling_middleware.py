import logging
from typing import Any
from collections.abc import Awaitable, Callable

from redis import Redis
from aiogram import BaseMiddleware
from aiogram.types import Update, TelegramObject

from .schemas import throttle_shemas
from .services.throttling_service import ThrottlingService


logger = logging.getLogger(__name__)


class ThrottlingMiddleware(BaseMiddleware):
    def __init__(
        self,
        redis: Redis,
        window1_size: int = 1, window1_limit: int = 3,
        window2_size: int = 10, window2_limit: int = 8,
        action_on_limit_hit: Awaitable | None = None,
        updates_to_throttle: tuple[Update] = (
            throttle_shemas.ATMMessage,
            throttle_shemas.ATMEditedMessage,
            throttle_shemas.ATMCallbackQuery,
            throttle_shemas.ATMWidgetQuery
        ),
        *args, **kwargs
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
        event: Update,
        data: dict[str, Any]
    ):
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
            update = throttle_shemas.ATMMessage(event.message.from_user.id)
            # Do not throttle albums
            if event.message.media_group_id is not None:
                return None
        elif event.edited_message:
            update = throttle_shemas.ATMEditedMessage(
                event.edited_message.from_user.id
            )
        elif event.guest_message:
            update = throttle_shemas.ATMGuestMessage(
                event.guest_message.from_user.id
            )
        elif event.message_reaction:
            user = event.message_reaction.user
            if user is None:
                return None
            update = throttle_shemas.ATMMessageReaction(user.id)
        elif event.callback_query:
            update = throttle_shemas.ATMCallbackQuery(
                event.callback_query.from_user.id
            )
        elif event.widget_query:
            update = throttle_shemas.ATMWidgetQuery(
                event.widget_query.from_user.id
            )
        elif event.shared_widget_query:
            update = throttle_shemas.ATMSharedWidgetQuery(
                event.shared_widget_query.from_user.id
            )
        elif event.poll_answer:
            user = event.poll_answer.user
            if user is None:
                return None
            update = throttle_shemas.ATMPollAnswer(user.id)
        elif event.chosen_inline_result:
            update = throttle_shemas.ATMChosenInlineResult(
                event.chosen_inline_result.from_user.id
            )
        elif event.chat_join_request:
            update = throttle_shemas.ATMChatJoinRequest(
                event.chat_join_request.from_user.id
            )
        elif event.business_message:
            update = throttle_shemas.ATMBusinessMessage(
                event.business_message.from_user.id
            )
        elif event.edited_business_message:
            update = throttle_shemas.ATMEditedBusinessMessage(
                event.edited_business_message.from_user.id
            )
        else:
            return None
        
        if type(update) not in self.updates_to_throttle:
            return None
        
        return update.user_id