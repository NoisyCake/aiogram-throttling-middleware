import logging
from typing import Any
from collections.abc import Awaitable, Callable

from redis import Redis
from aiogram import BaseMiddleware
from aiogram.types import Update, TelegramObject

from .throttling_service import ThrottlingService


logger = logging.getLogger(__name__)


class ThrottlingMiddleware(BaseMiddleware):
    def __init__(
        self,
        redis: Redis,
        window1_size: int = 4, window1_limit: int = 3,
        window2_size: int = 20, window2_limit: int = 8,
        action_on_limit_hit: Awaitable | None = None,
        *args, **kwargs
    ):
        self.throttling_service = ThrottlingService(redis)
        self.window1_size = window1_size
        self.window1_limit = window1_limit
        self.window2_size = window2_size
        self.window2_limit = window2_limit
        self.action_on_limit_hit = action_on_limit_hit
        self.args = args
        self.kwargs = kwargs
    
    
    async def __call__(
        self,
        handler: Callable[[TelegramObject, dict[str, Any]], Awaitable[Any]],
        event: Update,
        data: dict[str, Any]
    ):
        if event.message:
            update = event.message
            # Do not throttle albums
            if update.media_group_id is not None:
                return await handler(event, data)
        elif event.callback_query:
            update = event.callback_query
        else:
            return
        
        result1 = await self.throttling_service.set_window(
            name='window1',
            window_size=self.window1_size,
            window_limit=self.window1_limit,
            user_tg_id=update.from_user.id
        )
        if not result1:
            return
        
        result2 = await self.throttling_service.set_window(
            *self.args,
            name='window2',
            window_size=self.window2_size,
            window_limit=self.window2_limit,
            user_tg_id=update.from_user.id,
            action_on_limit_hit=self.action_on_limit_hit,
            **self.kwargs
        )
        if not result2:
            return
        
        logger.debug("Update goes further")
        return await handler(event, data)