from __future__ import annotations

import time
import logging
import asyncio
from typing import Any, TYPE_CHECKING
from collections.abc import Callable, Awaitable

if TYPE_CHECKING:
    from redis.asyncio import Redis

from .actions import actions


logger = logging.getLogger(__name__)


class ThrottlingService:
    def __init__(self, redis: Redis | None):
        self.redis = redis
        
        if redis is None:
            self.throttling: dict[str, dict[str, int | float]] = {}
            
            self._cleanup_task = asyncio.create_task(
                self.__throttling_dict_cleanup_loop()
            )
    
    
    async def set_window(
        self,
        name: str,
        window_size: int, window_limit: int,
        user_tg_id: int,
        action_on_limit_hit: Callable[..., Awaitable[object]] | None = None,
        *args: Any, **kwargs: Any
    ) -> bool:
        if self.redis is not None:
            return await self._set_window_with_redis(
                *args,
                redis=self.redis,
                name=name,
                window_size=window_size,
                window_limit=window_limit,
                user_tg_id=user_tg_id,
                action_on_limit_hit=action_on_limit_hit,
                **kwargs
            )
        else:
            return await self._set_window_default(
                *args,
                name=name,
                window_size=window_size,
                window_limit=window_limit,
                user_tg_id=user_tg_id,
                action_on_limit_hit=action_on_limit_hit,
                **kwargs
            )
    
    
    async def _set_window_default(
        self,
        name: str,
        window_size: int, window_limit: int,
        user_tg_id: int,
        action_on_limit_hit: Callable[..., Awaitable[object]] | None = None,
        pass_user_tg_id_to_action: bool = False,
        *args: Any, **kwargs: Any
    ) -> bool:
        key_name = f"{user_tg_id}:{name}"
        user_dict = self.throttling.setdefault(key_name, {})
        user_dict['count'] = user_dict.get('count', 0) + 1
        count = user_dict['count']
        
        if count == 1:
            user_dict['last_activity_time'] = time.perf_counter()
        
        if time.perf_counter() - user_dict['last_activity_time'] > window_size:
            user_dict['last_activity_time'] = time.perf_counter()
            user_dict['count'] = 1
            count = 1
        
        if count > window_limit:
            user_dict['last_activity_time'] = time.perf_counter()
            logger.debug(f"Throttling for window {name}")
            
            if (
                action_on_limit_hit is not None
                and user_dict.get('message_sent') != 1
            ):
                user_dict['message_sent'] = 1
                await self.__perform_action(
                    *args,
                    window_name=name,
                    user_tg_id=user_tg_id,
                    action=action_on_limit_hit,
                    pass_user_tg_id=pass_user_tg_id_to_action,
                    **kwargs
                )
            return False
        
        return True
    
    
    async def _set_window_with_redis(
        self,
        redis: Redis,
        name: str,
        window_size: int, window_limit: int,
        user_tg_id: int,
        action_on_limit_hit: Callable[..., Awaitable[object]] | None = None,
        pass_user_tg_id_to_action: bool = False,
        *args: Any, **kwargs: Any
    ) -> bool:
        key_name = f"throttling:{user_tg_id}:{name}"
        count = await redis.hincrby(key_name, 'count')
        
        if count == 1:
            await redis.expire(key_name, window_size)
                   
        if count > window_limit:
            if (
                action_on_limit_hit is not None
                and await redis.hsetnx(key_name, 'message_sent', 1)
            ):
                await self.__perform_action(
                    *args,
                    window_name=name,
                    user_tg_id=user_tg_id,
                    action=action_on_limit_hit,
                    pass_user_tg_id=pass_user_tg_id_to_action,
                    **kwargs
                )
            
            await redis.expire(key_name, window_size)
            
            logger.debug(f"Throttling for window {name}")
            return False
        
        return True
    
    
    async def __perform_action(
        self,
        window_name: str,
        user_tg_id: int,
        action: Callable[..., Awaitable[object]],
        pass_user_tg_id: bool = False,
        *args: Any, **kwargs: Any
    ):
        if action == actions.atm_send_message:
            await actions.send_message(
                *args, user_tg_id=user_tg_id, **kwargs
            )
        elif pass_user_tg_id:
            await action(
                *args, user_tg_id=user_tg_id, **kwargs
            )
        elif action is not None:
            await action(*args, **kwargs)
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