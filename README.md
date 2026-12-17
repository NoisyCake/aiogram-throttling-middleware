<div align="center" markdown>

<p align="center">
    <a href="https://github.com/NoisyCake/aiogram-throttling-middleware/blob/main/README.md"><u><b>ENGLISH</b></u></a> •
    <a href="https://github.com/NoisyCake/aiogram-throttling-middleware/blob/main/README.ru.md"><u><b>РУССКИЙ</b></u></a>
</p>

# aiogram-throttling-middleware

This package adds a ready-to-use Aiogram middleware for message throttling to your bot's backend.
</div>

## Features

- Throttling with two windows, whose sizes and limits are set on initialization
- A whitelist of users who are never throttled
- A choice of `dict` or `redis` storage for the middleware
- Custom actions when limits are hit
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
uv add aiogram-throttling-middleware[redis]
```

## Usage

The middleware must be instantiated inside a running async loop. The best place to do it is right where you register middlewares, in the `main` function.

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
    
    dp.update.middleware(ThrottlingMiddleware())
    
    await dp.start_polling(bot)


if __name__ == "__main__":
    asyncio.run(main())
```

![usage](https://raw.githubusercontent.com/NoisyCake/aiogram-throttling-middleware/main/docs/images/usage.png)

### Windows

The middleware supports 2 windows: a small one for burst spam and a large one for sustained spam. The sizes and limits of both windows are easy to change.

```python
ThrottlingMiddleware(
    window1_size=3,
    window1_limit=5,
    window2_size=30,
    window2_limit=20
)
```

The second window's arguments must be strictly greater than the corresponding arguments of the first one, otherwise you may run into unexpected behavior.

When a window's limit is reached, throttling kicks in, and further updates from the user are processed again only after `window_size` has passed. If the user sends another update before `window_size` has passed, the "mute" is extended by `window_size` from the moment the this update was received.

### User whitelist

To exclude users with specific Telegram IDs from throttling, pass those IDs in the `bypass_user_ids` argument.

```python
ThrottlingMiddleware(
    bypass_user_ids=[111111111, 222222222]
)
```

### Middleware storage

`aiogram-throttling-middleware` supports two kinds of internal storage: `dict`-based and `redis`.

Using `redis` (specifically its async client) is recommended, since it takes care of freeing memory on its own.

```python
from redis.asyncio import Redis


ThrottlingMiddleware(
    redis=Redis()
)
```

The `dict`-based storage uses Python dictionaries (`dict`) to track the number of messages within windows. The dictionary is cleaned up by a background loop.

### Actions

The middleware can perform the actions passed to it on the first throttling trigger within the **large window** (no `Action` is provided for the small window).

To create your own `Action`, define a class that inherits from this package's `BaseAction` class and implement a `perform_action` method with a `context: Context` parameter.

The package already includes the following `Action` for sending a message to the user.

```python
from aiogram.types import InputRichMessage
from aiogram_throttling_middleware import ThrottlingMiddleware
from aiogram_throttling_middleware.actions import Context, BaseAction


class SendMessageAction(BaseAction):
    def __init__(
        self, message: str | None = None,
        rich_message: InputRichMessage | None = None
    ):
        self.message = message
        self.rich_message = rich_message
        if message is None and rich_message is None:
            raise ValueError(
                "Either 'message' or 'rich_message' must be provided"
            )
    
    
    async def perform_action(
        self, context: Context
    ):
        if self.message is not None:
            await context.bot.send_message(
                chat_id=context.user_tg_id,
                text=self.message,
            )
        elif self.rich_message is not None:
            await context.bot.send_rich_message(
                chat_id=context.user_tg_id,
                rich_message=self.rich_message
            )


ThrottlingMiddleware(
    action_on_limit_hit=SendMessageAction(
        message="Throttling"
    )
)
```

![actions](https://raw.githubusercontent.com/NoisyCake/aiogram-throttling-middleware/main/docs/images/actions.png)

`context` has two attributes you can access inside `perform_action`: `user_tg_id: int`, the sender's Telegram ID, and `bot: Bot`, the instance of your Aiogram bot.

### Update filter

Finally, the middleware throttles only the updates passed to it on creation. Changing the list of handled updates from the default to a custom one is simple.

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
