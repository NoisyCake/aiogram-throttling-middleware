from __future__ import annotations

import time
import logging
import asyncio
from typing import TYPE_CHECKING

from aiogram import Bot
if TYPE_CHECKING:
    from redis.asyncio import Redis

from .window import Window
from .actions import Context, BaseAction


logger = logging.getLogger(__name__)


class ThrottlingStorage:
    def __init__(self, redis: Redis | None):
        self.redis = redis
        
        if redis is None:
            self.throttling: dict[str, dict[str, int | float]] = {}
            
            self._cleanup_task = asyncio.create_task(
                self.__throttling_dict_cleanup_loop()
            )
    
    
    async def set_window(
        self,
        window: Window,
        bot: Bot,
        user_tg_id: int
    ) -> bool:
        if self.redis is not None:
            return await self._set_window_with_redis(
                window=window,
                bot=bot,
                redis=self.redis,
                user_tg_id=user_tg_id
            )
        else:
            return await self._set_window_default(
                window=window,
                bot=bot,
                user_tg_id=user_tg_id
            )
    
    
    async def _set_window_default(
        self,
        window: Window,
        bot: Bot,
        user_tg_id: int
    ) -> bool:
        key_name = f"{user_tg_id}:{window.name}"
        user_dict = self.throttling.setdefault(key_name, {})
        user_dict['count'] = user_dict.get('count', 0) + 1
        count = user_dict['count']
        
        if count == 1:
            user_dict['last_activity_time'] = time.perf_counter()
        
        if time.perf_counter() - user_dict['last_activity_time'] > window.size:
            user_dict['last_activity_time'] = time.perf_counter()
            user_dict['count'] = 1
            user_dict['message_sent'] = 0
            count = 1
        
        if count > window.limit:
            user_dict['last_activity_time'] = time.perf_counter()
            logger.debug(f"Throttling for window {window.name}")
            
            if (
                window.action is not None
                and user_dict.get('message_sent') != 1
            ):
                user_dict['message_sent'] = 1
                await self.__perform_action(
                    bot=bot,
                    window_name=window.name,
                    user_tg_id=user_tg_id,
                    action=window.action
                )
            return False
        
        return True
    
    
    async def _set_window_with_redis(
        self,
        window: Window,
        bot: Bot,
        redis: Redis,
        user_tg_id: int
    ) -> bool:
        key_name = f"throttling:{user_tg_id}:{window.name}"
        count = await redis.hincrby(key_name, 'count')
        
        if count == 1:
            await redis.expire(key_name, window.size)
                   
        if count > window.limit:
            if (
                window.action is not None
                and await redis.hsetnx(key_name, 'message_sent', 1)
            ):
                await self.__perform_action(
                    bot=bot,
                    window_name=window.name,
                    user_tg_id=user_tg_id,
                    action=window.action
                )
            
            await redis.expire(key_name, window.size)
            
            logger.debug(f"Throttling for window {window.name}")
            return False
        
        return True
    
    
    async def __perform_action(
        self,
        bot: Bot,
        window_name: str,
        user_tg_id: int,
        action: BaseAction
    ):
        await action.perform_action(context=Context(
            bot=bot,
            user_tg_id=user_tg_id
        ))
        logger.debug(f"Throttle action completed for window {window_name}")
    
    
    async def __throttling_dict_cleanup_loop(self):
        while True:
            await asyncio.sleep(60 * 15)
            
            keys_to_delete: list[str] = []
            for key, user_dict in self.throttling.items():
                last_activity_time: float | None = user_dict.get(
                    'last_activity_time'
                )
                if (
                    last_activity_time is None
                    or time.perf_counter() - last_activity_time > 60 * 15
                ):
                    keys_to_delete.append(key)
            
            if keys_to_delete:
                for key in keys_to_delete:
                    self.throttling.pop(key, None)
                logger.debug("Throttling dict was cleaned")