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
        now = time.perf_counter()
        
        # Start a new window if there is none or it has expired
        if 'expires_at' not in user_dict or now > user_dict['expires_at']:
            user_dict['count'] = 0
            user_dict['expires_at'] = now + window.size
        
        # Increase update counter
        user_dict['count'] += 1
        count = user_dict['count']
        
        if count > window.limit:
            # Mute user on first update over the limit
            if count == window.limit + 1:
                user_dict['expires_at'] = now + window.effective_mute_duration
                
                if window.action is not None:
                    await self.__perform_action(
                        bot=bot,
                        window_name=window.name,
                        user_tg_id=user_tg_id,
                        action=window.action
                    )
            # Extend mute on update if already muted
            elif window.extend_mute:
                user_dict['expires_at'] = now + window.effective_mute_duration
            
            logger.debug(f"Throttling for window {window.name}")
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
        
        # Increase update counter and start the window if it's new
        async with redis.pipeline() as pipe:
            pipe.hincrby(key_name, 'count')
            pipe.expire(key_name, window.size, nx=True)
            count, _ = await pipe.execute()
        
        if count > window.limit:
            # Mute user on first update over the limit
            if count == window.limit + 1:
                await redis.expire(key_name, window.effective_mute_duration)
                
                if window.action is not None:
                    await self.__perform_action(
                        bot=bot,
                        window_name=window.name,
                        user_tg_id=user_tg_id,
                        action=window.action
                    )
            # Extend mute on update if already muted
            elif window.extend_mute:
                await redis.expire(key_name, window.effective_mute_duration)
            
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
            
            now = time.perf_counter()
            keys_to_delete: list[str] = []
            for key, user_dict in self.throttling.items():
                if now > user_dict.get('expires_at', 0):
                    keys_to_delete.append(key)
            
            if keys_to_delete:
                for key in keys_to_delete:
                    self.throttling.pop(key, None)
                logger.debug("Throttling dict was cleaned")