import pytest
import pytest_asyncio
from fakeredis import FakeAsyncRedis
from pytest_mock import MockerFixture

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