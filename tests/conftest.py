from datetime import datetime, timezone

import pytest
import pytest_asyncio
from aiogram import Bot, Dispatcher
from fakeredis import FakeAsyncRedis
from pytest_mock import MockerFixture
from aiogram.types import (
    Update, Message,
    CallbackQuery, InlineQuery,
    Chat, User
)

from aiogram_throttling_middleware.storage import ThrottlingStorage


@pytest.fixture
def first_user_id():
    return 111111111


@pytest.fixture
def second_user_id():
    return 222222222


@pytest.fixture
def third_user_id():
    return 333333333


@pytest.fixture
def first_bot_id():
    return 111


@pytest.fixture
def second_bot_id():
    return 222


@pytest.fixture
def third_bot_id():
    return 333


@pytest.fixture(params=['dict', 'redis'])
def redis(request: pytest.FixtureRequest):
    if request.param == 'dict':
        return None
    return FakeAsyncRedis()


@pytest.fixture
def fake_redis():
    return FakeAsyncRedis()


@pytest_asyncio.fixture
async def throttling_storage(redis: None | FakeAsyncRedis):
    return ThrottlingStorage(redis)


@pytest.fixture
def timer(mocker: MockerFixture):
    timer = mocker.patch(
        'aiogram_throttling_middleware.storage.time.perf_counter',
        return_value=0
    )
    mocker.patch('time.time', new=timer)
    return timer


@pytest.fixture
def bot():
    return Bot(token='1111111111:sgM4P3telDAW0B9egwOiB3lElq1mXXbOxiY')


@pytest.fixture
def handled():
    # Ids of messages that reached the handler
    result: list[int] = []
    return result


@pytest.fixture
def dp(handled: list[int]):
    dp = Dispatcher()
    
    async def process_message(message: Message):
        handled.append(message.message_id)
    
    async def process_business_message(business_message: Message):
        handled.append(business_message.message_id)
    
    async def process_callback(callback: CallbackQuery):
        handled.append(int(callback.id))
    
    async def process_inline_query(inline_query: InlineQuery):
        handled.append(int(inline_query.id))
    
    dp.message.register(process_message)
    dp.business_message.register(process_business_message)
    dp.callback_query.register(process_callback)
    dp.inline_query.register(process_inline_query)
    
    return dp


@pytest.fixture
def get_message_update():
    def _create(
        update_id: int, user_id: int,
        media_group_id: str | None = None,
        business_message: bool = False
    ):
        if not business_message:
            return Update(
                update_id=update_id,
                message=Message(
                    message_id=update_id,
                    date=datetime.now(timezone.utc),
                    chat=Chat(
                        id=user_id,
                        type='private'
                    ),
                    from_user=User(
                        id=user_id,
                        is_bot=False,
                        first_name="Random Username"
                    ),
                    media_group_id=media_group_id
                )
            )
        else:
            return Update(
                update_id=update_id,
                business_message=Message(
                    message_id=update_id,
                    date=datetime.now(timezone.utc),
                    chat=Chat(
                        id=user_id,
                        type='private'
                    ),
                    from_user=User(
                        id=user_id,
                        is_bot=False,
                        first_name="Random Username"
                    ),
                    media_group_id=media_group_id
                )
            )
    
    return _create


@pytest.fixture
def get_callback_update():
    def _create(update_id: int, user_id: int):
        return Update(
            update_id=update_id,
            callback_query=CallbackQuery(
                id=str(update_id),
                from_user=User(
                    id=user_id,
                    is_bot=False,
                    first_name="Random Username"
                ),
                chat_instance='string'
            )
        )
    
    return _create


@pytest.fixture
def get_inline_query_update():
    def _create(update_id: int, user_id: int):
        return Update(
            update_id=update_id,
            inline_query=InlineQuery(
                id=str(update_id),
                from_user=User(
                    id=user_id,
                    is_bot=False,
                    first_name="Random Username"
                ),
                query='query',
                offset='offset'
            )
        )
    
    return _create