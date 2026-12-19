<div align="center" markdown>

<p align="center">
    <a href="https://github.com/NoisyCake/aiogram-throttling-middleware/blob/main/README.md"><u><b>ENGLISH</b></u></a> •
    <a href="https://github.com/NoisyCake/aiogram-throttling-middleware/blob/main/README.ru.md"><u><b>РУССКИЙ</b></u></a>
</p>

# aiogram-throttling-middleware

This package provides a ready-to-use middleware for throttling updates in Aiogram bots.
</div>

## Features

- Window-based throttling: the number of windows, their sizes, limits and other parameters are set on initialization
- Multi-bot support: limits are counted separately for each bot sharing a `Dispatcher` or a Redis server
- Custom actions when window limits are hit
- A whitelist of users who are never throttled
- A choice of `dict` or `redis` storage for the middleware
- A filter for the update types to throttle

## Installation

With pip:
```bash
pip install aiogram-throttling-middleware
```

With uv:
```bash
uv add aiogram-throttling-middleware
```

If you use `redis` as storage:
```bash
pip install "aiogram-throttling-middleware[redis]"
```

Or:

```bash
uv add "aiogram-throttling-middleware[redis]"
```

## How it works

The internals are fairly simple. For every user who sends an update to the bot, the middleware creates windows. If the user sends more than `limit` updates within a window's lifetime (`size`), the middleware drops their further updates for `mute_duration`. If the user sends another update before `mute_duration` is over, depending on `extend_mute`, the middleware either restarts the `mute_duration` countdown or does nothing.

Every feature is described in more detail below. Default values and raised exceptions are documented in the package's docstrings.

## Usage

The middleware must be instantiated inside a running async loop. The best place to do it is right where you register middlewares, in the `main` function.

Beginners can use the `simple` constructor, which has easy-to-understand parameters and is probably a good fit for 90% of simple bots. `simple` creates two windows: `short` (1 s, limit 3) against active spam and `long` (10 s, limit 8) against slower flooding.

All values can be changed via the `short_size`, `short_limit`, `long_size` and `long_limit` parameters. You can pass a message (`str` or `InputRichMessage`) to `message_on_long_limit_hit`, and the user will receive it when muted by the second window:

```python
ThrottlingMiddleware.simple(message_on_long_limit_hit="Throttling")
```

### Example

```python
import asyncio

from aiogram.types import Message
from aiogram import Bot, Dispatcher, Router
from aiogram_throttling_middleware import ThrottlingMiddleware


dp = Dispatcher()
bot = Bot(token=TELEGRAM_BOT_TOKEN)

router = Router()


@router.message()
async def process_message(message: Message):
    await message.answer("Message processed")


async def main() -> None:
    dp.include_router(router)
    
    dp.update.middleware(ThrottlingMiddleware.simple())
    
    await dp.start_polling(bot)


if __name__ == "__main__":
    asyncio.run(main())
```

![usage](https://raw.githubusercontent.com/NoisyCake/aiogram-throttling-middleware/main/docs/images/usage.png)

## Advanced usage

### Windows

The middleware supports any number of windows, each with its own size, update limit, mute duration, mute extension setting and an action performed when the limit is hit.

```python
from aiogram_throttling_middleware import ThrottlingMiddleware, Window


ThrottlingMiddleware(
    windows=(
        Window(
            name='window1',
            size=1,
            limit=3
        ),
        Window(
            name='window2',
            size=10,
            limit=8,
            mute_duration=60,
            extend_mute=False
        )
    )
)
```

> [!TIP]
> A tip for beginners: keep the default windows, test how the middleware works and adjust them if needed.

#### Actions

Each window can perform the action passed to it at the moment the user gets muted.

To create your own `Action`, define a class that inherits from this package's `BaseAction` class and implement a `perform_action` method with a `context: Context` parameter.

The package already includes the following `SendMessageAction` for sending a message to the user.

```python
from aiogram.types import InputRichMessage
from aiogram_throttling_middleware.actions import Context, BaseAction
from aiogram_throttling_middleware import ThrottlingMiddleware, Window


class SendMessageAction(BaseAction):
    def __init__(self, message: str | InputRichMessage):
        self.message = message
    
    
    async def perform_action(
        self, context: Context
    ):
        ec = context.event_context
        chat_id = ec.chat_id or ec.user_id
        if chat_id is None:
            return
        
        if isinstance(self.message, InputRichMessage):
            await context.bot.send_rich_message(
                chat_id=chat_id,
                message_thread_id=ec.thread_id,
                business_connection_id=ec.business_connection_id,
                rich_message=self.message,
            )
        else:
            await context.bot.send_message(
                chat_id=chat_id,
                message_thread_id=ec.thread_id,
                business_connection_id=ec.business_connection_id,
                text=self.message,
            )


ThrottlingMiddleware(
    windows=(
        Window(
            name='window',
            size=1,
            limit=3,
            action=SendMessageAction(message="Throttling")
        ),
    )
)
```

![actions](https://raw.githubusercontent.com/NoisyCake/aiogram-throttling-middleware/main/docs/images/actions.png)

`context` has three attributes you can access inside `perform_action`: `bot: aiogram.Bot`, the instance of the Aiogram bot that received the update, `update: Update`, the Aiogram object of the incoming update, and `event_context: EventContext`, additional context of the update: [source](https://github.com/aiogram/aiogram/blob/dev-3.x/aiogram/dispatcher/middlewares/user_context.py).

### User whitelist

To exclude users with specific Telegram IDs from throttling, pass those IDs in the `bypass_user_ids` argument.

```python
ThrottlingMiddleware(bypass_user_ids=[111111111, 222222222])
```

### Middleware storage

`aiogram-throttling-middleware` supports two kinds of internal storage: `dict`-based and `redis`.

Using `redis` (specifically its async client) is recommended, since it takes care of freeing memory on its own.

```python
from redis.asyncio import Redis


ThrottlingMiddleware(redis=Redis())
```

The `dict`-based storage uses Python dictionaries (`dict`) to track the number of updates within windows. The dictionary is cleaned up by a background loop.

### Update filter

The middleware throttles only the update types passed to it on creation.

```python
from aiogram_throttling_middleware import ThrottlingMiddleware, updates


ThrottlingMiddleware(
    updates_to_throttle=(
        updates.ATMMessage,
        updates.ATMCallbackQuery
    )
)
```

## License

aiogram-throttling-middleware is distributed under the [MIT License](https://github.com/NoisyCake/aiogram-throttling-middleware/blob/main/LICENSE).

## Contributing

Suggestions, bug reports, and pull requests are welcome!
