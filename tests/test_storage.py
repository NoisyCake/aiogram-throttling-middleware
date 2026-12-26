# pyright: reportPrivateUsage=false
import logging
import asyncio

import pytest
from pytest_mock import MockType, MockerFixture

from aiogram_throttling_middleware.window import Window
from aiogram_throttling_middleware.storage import (
    ThrottlingStorage, SetWindowResult
)


logger = logging.getLogger(__name__)


@pytest.mark.asyncio
async def test_pass(
    first_user_id: int, first_bot_id: int,
    throttling_storage: ThrottlingStorage,
    timer: MockType
):
    window = Window(name='window', size=1, limit=3)
    
    results = [
        await throttling_storage.set_window(
            window=window, bot_id=first_bot_id, user_tg_id=first_user_id
        )
        for _ in range(3)
    ]
    
    timer.return_value += 1.1
    
    results.extend([
        await throttling_storage.set_window(
            window=window, bot_id=first_bot_id, user_tg_id=first_user_id
        )
        for _ in range(3)
    ])
    
    assert results == [
        SetWindowResult.PASS,
        SetWindowResult.PASS,
        SetWindowResult.PASS,
        SetWindowResult.PASS,
        SetWindowResult.PASS,
        SetWindowResult.PASS
    ]


@pytest.mark.asyncio
async def test_mute(
    first_user_id: int, first_bot_id: int,
    throttling_storage: ThrottlingStorage
):
    window = Window(name='window', size=1, limit=3)
    
    results = [
        await throttling_storage.set_window(
            window=window, bot_id=first_bot_id, user_tg_id=first_user_id
        )
        for _ in range(4)
    ]
    
    assert results == [
        SetWindowResult.PASS,
        SetWindowResult.PASS,
        SetWindowResult.PASS,
        SetWindowResult.MUTE
    ]


@pytest.mark.asyncio
async def test_block(
    first_user_id: int, first_bot_id: int,
    throttling_storage: ThrottlingStorage,
    timer: MockType
):
    window = Window(name='window', size=1, limit=3)
    
    results = [
        await throttling_storage.set_window(
            window=window, bot_id=first_bot_id, user_tg_id=first_user_id
        )
        for _ in range(5)
    ]
    
    timer.return_value += 1
    
    results.extend([
        await throttling_storage.set_window(
            window=window, bot_id=first_bot_id, user_tg_id=first_user_id
        )
        for _ in range(2)
    ])
    
    assert results == [
        SetWindowResult.PASS,
        SetWindowResult.PASS,
        SetWindowResult.PASS,
        SetWindowResult.MUTE,
        SetWindowResult.BLOCK,
        SetWindowResult.BLOCK,
        SetWindowResult.BLOCK
    ]


@pytest.mark.asyncio
async def test_extend_mute(
    first_user_id: int, first_bot_id: int,
    throttling_storage: ThrottlingStorage,
    timer: MockType
):
    window = Window(name='window', size=1, limit=1)
    
    results = [
        await throttling_storage.set_window(
            window=window, bot_id=first_bot_id, user_tg_id=first_user_id
        )
        for _ in range(2)
    ]
    
    timer.return_value += 1
    
    results.append(await throttling_storage.set_window(
        window=window, bot_id=first_bot_id, user_tg_id=first_user_id
    ))
    
    timer.return_value += 1
    
    results.append(await throttling_storage.set_window(
        window=window, bot_id=first_bot_id, user_tg_id=first_user_id
    ))
    
    assert results == [
        SetWindowResult.PASS,
        SetWindowResult.MUTE,
        SetWindowResult.BLOCK,
        SetWindowResult.BLOCK
    ]


@pytest.mark.asyncio
async def test_no_extend_mute(
    first_user_id: int, first_bot_id: int,
    throttling_storage: ThrottlingStorage,
    timer: MockType
):
    window = Window(name='window', size=1, limit=1, extend_mute=False)
    
    results = [
        await throttling_storage.set_window(
            window=window, bot_id=first_bot_id, user_tg_id=first_user_id
        )
        for _ in range(2)
    ]
    
    timer.return_value += 1
    
    results.append(await throttling_storage.set_window(
        window=window, bot_id=first_bot_id, user_tg_id=first_user_id
    ))
    
    timer.return_value += 1
    
    results.append(await throttling_storage.set_window(
        window=window, bot_id=first_bot_id, user_tg_id=first_user_id
    ))
    
    assert results == [
        SetWindowResult.PASS,
        SetWindowResult.MUTE,
        SetWindowResult.BLOCK,
        SetWindowResult.PASS
    ]


@pytest.mark.asyncio
async def test_mute_duration(
    first_user_id: int, first_bot_id: int,
    throttling_storage: ThrottlingStorage,
    timer: MockType
):
    window = Window(name='window', size=1, limit=1, mute_duration=10)
    
    results = [
        await throttling_storage.set_window(
            window=window, bot_id=first_bot_id, user_tg_id=first_user_id
        )
        for _ in range(2)
    ]
    
    timer.return_value += 10
    
    results.append(await throttling_storage.set_window(
        window=window, bot_id=first_bot_id, user_tg_id=first_user_id
    ))
    
    timer.return_value += 11
    
    results.append(await throttling_storage.set_window(
        window=window, bot_id=first_bot_id, user_tg_id=first_user_id
    ))
    
    assert results == [
        SetWindowResult.PASS,
        SetWindowResult.MUTE,
        SetWindowResult.BLOCK,
        SetWindowResult.PASS
    ]


@pytest.mark.asyncio
async def test_multi_users(
    first_user_id: int, second_user_id: int, third_user_id: int,
    first_bot_id: int,
    throttling_storage: ThrottlingStorage
):
    window = Window(name='window', size=1, limit=3)
    
    user1_results = [
        await throttling_storage.set_window(
            window=window, bot_id=first_bot_id, user_tg_id=first_user_id
        )
        for _ in range(4)
    ]
    user2_results = [
        await throttling_storage.set_window(
            window=window, bot_id=first_bot_id, user_tg_id=second_user_id
        )
        for _ in range(5)
    ]
    user3_results = [
        await throttling_storage.set_window(
            window=window, bot_id=first_bot_id, user_tg_id=third_user_id
        )
        for _ in range(2)
    ]
    
    assert user1_results == [
        SetWindowResult.PASS,
        SetWindowResult.PASS,
        SetWindowResult.PASS,
        SetWindowResult.MUTE
    ]
    assert user2_results == [
        SetWindowResult.PASS,
        SetWindowResult.PASS,
        SetWindowResult.PASS,
        SetWindowResult.MUTE,
        SetWindowResult.BLOCK
    ]
    assert user3_results == [
        SetWindowResult.PASS,
        SetWindowResult.PASS
    ]


@pytest.mark.asyncio
async def test_multi_bots(
    first_user_id: int,
    first_bot_id: int, second_bot_id: int, third_bot_id: int,
    throttling_storage: ThrottlingStorage
):
    window = Window(name='window', size=1, limit=3)
    
    bot1_results = [
        await throttling_storage.set_window(
            window=window, bot_id=first_bot_id, user_tg_id=first_user_id
        )
        for _ in range(4)
    ]
    bot2_results = [
        await throttling_storage.set_window(
            window=window, bot_id=second_bot_id, user_tg_id=first_user_id
        )
        for _ in range(5)
    ]
    bot3_results = [
        await throttling_storage.set_window(
            window=window, bot_id=third_bot_id, user_tg_id=first_user_id
        )
        for _ in range(2)
    ]
    
    assert bot1_results == [
        SetWindowResult.PASS,
        SetWindowResult.PASS,
        SetWindowResult.PASS,
        SetWindowResult.MUTE
    ]
    assert bot2_results == [
        SetWindowResult.PASS,
        SetWindowResult.PASS,
        SetWindowResult.PASS,
        SetWindowResult.MUTE,
        SetWindowResult.BLOCK
    ]
    assert bot3_results == [
        SetWindowResult.PASS,
        SetWindowResult.PASS
    ]


@pytest.mark.asyncio
async def test_dict_cleanup(
    first_user_id: int, first_bot_id: int,
    mocker: MockerFixture, timer: MockType
):
    storage = ThrottlingStorage(redis=None)
    
    await storage.set_window(
        Window(name='window1', size=1, limit=3),
        bot_id=first_bot_id,
        user_tg_id=first_user_id
    )
    await storage.set_window(
        Window(name='window2', size=2, limit=3),
        bot_id=first_bot_id,
        user_tg_id=first_user_id
    )
    assert storage._cleanup_task is not None
    storage._cleanup_task.cancel()
    
    timer.return_value += 1.1
    
    mocker.patch(
        'aiogram_throttling_middleware.storage.asyncio.sleep',
        side_effect=[None, asyncio.CancelledError()]
    )
    with pytest.raises(asyncio.CancelledError):
        await storage._throttling_dict_cleanup_loop()
    
    assert list(storage.throttling) == [
        f'{first_bot_id}:{first_user_id}:window2'
    ]