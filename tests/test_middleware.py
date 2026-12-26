import logging
from collections.abc import Callable

import pytest
from redis.asyncio import Redis
from aiogram.types import Update
from aiogram import Bot, Dispatcher
from pytest_mock import MockType, MockerFixture

from aiogram_throttling_middleware import ThrottlingMiddleware, Window
from aiogram_throttling_middleware.updates import (
    ATMMessage,
    ATMCallbackQuery,
    ATMBusinessMessage
)


logger = logging.getLogger(__name__)


@pytest.mark.asyncio
async def test_simple(
    bot: Bot, dp: Dispatcher, handled: list[int],
    get_message_update: Callable[[int, int], Update],
    first_user_id: int
):
    dp.update.middleware(ThrottlingMiddleware.simple())
    
    for i in range(1, 6):
        await dp.feed_update(
            bot=bot,
            update=get_message_update(i, first_user_id)
        )
    
    assert handled == [1, 2, 3]


@pytest.mark.asyncio
async def test_same_window_names(dp: Dispatcher):
    with pytest.raises(ValueError):
        dp.update.middleware(ThrottlingMiddleware(
            windows=[
                Window(
                    name='window',
                    size=3,
                    limit=5
                ),
                Window(
                    name='window',
                    size=12,
                    limit=10
                )
            ]
        ))


@pytest.mark.asyncio
async def test_bypass_user_ids(
    bot: Bot, dp: Dispatcher, handled: list[int],
    get_message_update: Callable[[int, int], Update],
    first_user_id: int, second_user_id: int, third_user_id: int
):
    dp.update.middleware(ThrottlingMiddleware(
        bypass_user_ids=[first_user_id, second_user_id]
    ))
    
    for i in range(10, 16):
        await dp.feed_update(
            bot=bot,
            update=get_message_update(i, first_user_id)
        )
    
    assert handled == [10, 11, 12, 13, 14, 15]
    
    for i in range(20, 26):
        await dp.feed_update(
            bot=bot,
            update=get_message_update(i, second_user_id)
        )
    
    assert handled[6:] == [20, 21, 22, 23, 24, 25]
    
    for i in range(30, 36):
        await dp.feed_update(
            bot=bot,
            update=get_message_update(i, third_user_id)
        )
    
    assert handled[12:] == [30, 31, 32]


@pytest.mark.asyncio
async def test_redis(
    bot: Bot, dp: Dispatcher, fake_redis: Redis, handled: list[int],
    get_message_update: Callable[[int, int], Update],
    first_user_id: int
):
    dp.update.middleware(ThrottlingMiddleware(redis=fake_redis))
    
    for i in range(1, 6):
        await dp.feed_update(
            bot=bot,
            update=get_message_update(i, first_user_id)
        )
    
    assert handled == [1, 2, 3]


@pytest.mark.asyncio
async def test_actions(
    bot: Bot, dp: Dispatcher, handled: list[int],
    get_message_update: Callable[[int, int], Update],
    first_user_id: int,
    mocker: MockerFixture, timer: MockType
):
    send_message = mocker.patch.object(bot, 'send_message')
    
    dp.update.middleware(ThrottlingMiddleware.simple(
        message_on_long_limit_hit='Throttling'
    ))
    
    await dp.feed_update(bot=bot, update=get_message_update(1, first_user_id))
    await dp.feed_update(bot=bot, update=get_message_update(2, first_user_id))
    await dp.feed_update(bot=bot, update=get_message_update(3, first_user_id))
    
    timer.return_value += 1.1
    
    await dp.feed_update(bot=bot, update=get_message_update(4, first_user_id))
    await dp.feed_update(bot=bot, update=get_message_update(5, first_user_id))
    await dp.feed_update(bot=bot, update=get_message_update(6, first_user_id))
    
    timer.return_value += 1.1
    
    await dp.feed_update(bot=bot, update=get_message_update(7, first_user_id))
    await dp.feed_update(bot=bot, update=get_message_update(8, first_user_id))
    await dp.feed_update(bot=bot, update=get_message_update(9, first_user_id))
    
    timer.return_value += 1.1
    
    await dp.feed_update(bot=bot, update=get_message_update(10, first_user_id))
    await dp.feed_update(bot=bot, update=get_message_update(11, first_user_id))
    
    send_message.assert_awaited_once_with(
        chat_id=first_user_id,
        message_thread_id=None,
        business_connection_id=None,
        text='Throttling'
    )
    assert handled == [1, 2, 3, 4, 5, 6, 7, 8]


@pytest.mark.asyncio
async def test_updates_to_throttle(
    bot: Bot, dp: Dispatcher, handled: list[int],
    get_message_update: Callable[[int, int], Update],
    get_callback_update: Callable[[int, int], Update],
    first_user_id: int
):
    dp.update.middleware(ThrottlingMiddleware(
        updates_to_throttle=[ATMCallbackQuery]
    ))
    
    for i in range(1, 6):
        await dp.feed_update(
            bot=bot,
            update=get_message_update(i, first_user_id)
        )
    
    for i in range(1, 6):
        await dp.feed_update(
            bot=bot,
            update=get_callback_update(i, first_user_id)
        )
    
    
    assert handled == [1, 2, 3, 4, 5, 1, 2, 3]


@pytest.mark.asyncio
async def test_missing_update_type(
    bot: Bot, dp: Dispatcher, handled: list[int],
    get_inline_query_update: Callable[[int, int], Update],
    first_user_id: int
):
    dp.update.middleware(ThrottlingMiddleware())
    
    for i in range(1, 11):
        await dp.feed_update(
            bot=bot,
            update=get_inline_query_update(i, first_user_id)
        )
    
    assert handled == [1, 2, 3, 4, 5, 6, 7, 8, 9, 10]


@pytest.mark.asyncio
async def test_albums(
    bot: Bot, dp: Dispatcher, handled: list[int],
    get_message_update: Callable[[int, int, str | None, bool], Update],
    first_user_id: int
):
    dp.update.middleware(ThrottlingMiddleware(
        updates_to_throttle=[
            ATMMessage,
            ATMBusinessMessage
        ]
    ))
    
    for i in range(1, 6):
        await dp.feed_update(
            bot=bot,
            update=get_message_update(i, first_user_id, str(i), False)
        )
    
    for i in range(1, 6):
        await dp.feed_update(
            bot=bot,
            update=get_message_update(i, first_user_id, str(i), True)
        )
    
    assert handled == [1, 2, 3, 4, 5, 1, 2, 3, 4, 5]