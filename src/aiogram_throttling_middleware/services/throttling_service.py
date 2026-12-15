import logging
from typing import Any
from collections.abc import Callable, Awaitable

from redis.asyncio import Redis


logger = logging.getLogger(__name__)


class ThrottlingService:
    def __init__(self, redis: Redis):
        self.redis = redis
    
    
    async def set_window(
        self,
        name: str,
        window_size: int, window_limit: int,
        user_tg_id: int,
        action_on_limit_hit: Callable[..., Awaitable[object]] | None = None,
        *args: Any, **kwargs: Any
    ) -> bool:
        key_name = f"throttling:{user_tg_id}:{name}"
        count = await self.redis.hincrby(key_name, 'count')
        
        if count == 1:
            await self.redis.expire(key_name, window_size)
                   
        if count > window_limit:
            if (
                action_on_limit_hit is not None
                and await self.redis.hsetnx(key_name, 'message_sent', 1)
            ):
                await action_on_limit_hit(*args, **kwargs)
                logger.debug(f"Throttle message send for window {name}")
            
            await self.redis.expire(key_name, window_size)
            
            logger.debug(f"Throttling for window {name}")
            return False
        
        return True