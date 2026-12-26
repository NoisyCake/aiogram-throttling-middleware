from __future__ import annotations

import time
import logging
import asyncio
from enum import StrEnum
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from redis.asyncio import Redis

from .window import Window


logger = logging.getLogger(__name__)


class SetWindowResult(StrEnum):
    PASS = 'pass'
    MUTE = 'mute'
    BLOCK = 'block'


class ThrottlingStorage:
    def __init__(self, redis: Redis | None):
        self.redis = redis
        
        self._cleanup_task: asyncio.Task[None] | None = None
        if redis is None:
            self.throttling: dict[str, dict[str, int | float]] = {}
            
    
    
    async def set_window(
        self,
        window: Window,
        bot_id: int,
        user_tg_id: int
    ) -> SetWindowResult:
        if self.redis is None:
            return await self._set_window_default(
                window=window,
                bot_id=bot_id,
                user_tg_id=user_tg_id
            )
        else:
            return await self._set_window_with_redis(
                window=window,
                redis=self.redis,
                bot_id=bot_id,
                user_tg_id=user_tg_id
            )
    
    
    async def _set_window_default(
        self,
        window: Window,
        bot_id: int,
        user_tg_id: int
    ) -> SetWindowResult:
        if self._cleanup_task is None:
            self._cleanup_task = asyncio.create_task(
                self._throttling_dict_cleanup_loop()
            )
        
        key_name = f"{bot_id}:{user_tg_id}:{window.name}"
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
            logger.debug(f"Throttling for window {window.name}")
            # Mute user on first update over the limit
            if count == window.limit + 1:
                user_dict['expires_at'] = now + window.effective_mute_duration
                return SetWindowResult.MUTE
            # Extend mute on update if already muted
            elif window.extend_mute:
                user_dict['expires_at'] = now + window.effective_mute_duration
            
            return SetWindowResult.BLOCK
        
        return SetWindowResult.PASS
    
    
    async def _set_window_with_redis(
        self,
        window: Window,
        redis: Redis,
        bot_id: int,
        user_tg_id: int
    ) -> SetWindowResult:
        key_name = f"atm_throttling:{bot_id}:{user_tg_id}:{window.name}"
        
        # Increase update counter and start the window if it's new
        async with redis.pipeline() as pipe:
            pipe.hincrby(key_name, 'count')
            pipe.expire(key_name, window.size, nx=True)
            count, _ = await pipe.execute()
        
        if count > window.limit:
            logger.debug(f"Throttling for window {window.name}")
            # Mute user on first update over the limit
            if count == window.limit + 1:
                await redis.expire(key_name, window.effective_mute_duration)
                return SetWindowResult.MUTE
            # Extend mute on update if already muted
            elif window.extend_mute:
                await redis.expire(key_name, window.effective_mute_duration)
            
            return SetWindowResult.BLOCK
        
        return SetWindowResult.PASS
    
    
    async def _throttling_dict_cleanup_loop(self):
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