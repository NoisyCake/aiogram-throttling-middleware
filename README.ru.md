<div align="center" markdown>

<p align="center">
    <a href="https://github.com/NoisyCake/aiogram-throttling-middleware/blob/main/README.md"><u><b>ENGLISH</b></u></a> •
    <a href="https://github.com/NoisyCake/aiogram-throttling-middleware/blob/main/README.ru.md"><u><b>РУССКИЙ</b></u></a>
</p>

# aiogram-throttling-middleware

Данный пакет добавит готовую Aiogram-мидлварь для тротлинга сообщений в бэкенд вашего бота.
</div>

## Преимущества

- Тротлинг по двум окнам, размеры и лимиты которых устанавливаются при инициализации
- Белый список пользователей, к которым не будет применён тротлинг
- Возможность выбрать `dict` или `redis` хранилище для работы мидлвари
- Кастомные действия при достижении лимитов
- Фильтр типов апдейтов, к которым будет применён тротлинг

## Установка

Через pip:
```bash
pip install aiogram-throttling-middleware
```

Через uv:
```bash
uv add aiogram-throttling-middleware
```

Если в качестве хранилища используется `redis`:
```bash
uv add aiogram-throttling-middleware[redis]
```

## Использование

Создавать экземпляр мидлвари необходимо в работающем async loop. Лучше всего делать это непосредственно при подключении мидлварей в функции `main`.

### Пример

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

### Окна

Представленная throttling мидлварь поддерживает 2 окна: малое — для активного спама, и большое — для продолжительного спама. Размеры и лимиты обоих окон могут быть легко изменены.

```python
ThrottlingMiddleware(
    window1_size=3,
    window1_limit=5,
    window2_size=30,
    window2_limit=20
)
```

Аргументы второго окна должны быть строго больше соответствующих аргументов первого, чтобы не столкнуться с неожиданным поведением.

При достижении лимита окна срабатывает тротлинг, и следующие апдейты от пользователя будут снова обрабатываться только после истечения `window_size`. Если пользователь снова отправит апдейт до истечения `window_size`, "мут" будет продлён на `window_size` с момента получения этого апдейта.

### Белый список пользователей

Чтобы тротлинг не применялся к пользователям с определёнными Telegram-ID, нужно указать эти ID в аргументе `bypass_user_ids`.

```python
ThrottlingMiddleware(
    bypass_user_ids=[111111111, 222222222]
)
```

### Хранилище мидлвари

`aiogram-throttling-middleware` поддерживает два вида хранилища для внутреннего использования: `dict`-based и `redis`.

Рекомендуется использовать именно `redis` (а именно его асинхронный клиент), поскольку он самостоятельно справляется с очисткой памяти.

```python
from redis.asyncio import Redis


ThrottlingMiddleware(
    redis=Redis()
)
```

`dict`-based хранилище использует Python-словари (`dict`) для отслеживания количества сообщений внутри окон. Очистка словаря происходит с помощью фонового цикла.

### Actions

Мидлварь может выполнять переданные ей действия на первое срабатывание тротлинга внутри **большого окна** (для малого окна `Action` не предусмотрено).

Чтобы создать свой `Action`, необходимо описать класс, наследуемый от класса `BaseAction` текущего пакета, и определить в нём функцию `perform_action` с параметром `context: Context`.

В пакет уже включён следующий `Action` для отправки сообщения пользователю.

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

`context` будет содержать два атрибута, к которым можно обращаться внутри `perform_action`: `user_tg_id: int` — Telegram-ID отправителя и `bot: Bot` — инстанс созданного Aiogram бота.

### Фильтр апдейтов

И, наконец, мидлварь тротлит только те апдейты, которые были переданы ей при создании. Список обрабатывающихся апдейтов можно изменить с дефолтного на произвольный довольно просто.

```python
from aiogram_throttling_middleware import ThrottlingMiddleware, updates


ThrottlingMiddleware(
    updates_to_throttle=(
        updates.ATMMessage,
        updates.ATMCallbackQuery
    )
)
```

## Лицензия

aiogram-throttling-middleware распространяется под [лицензией MIT](https://github.com/NoisyCake/aiogram-throttling-middleware/blob/main/LICENSE).

## Contributing

Предложения, сообщения об ошибках и pull requests приветствуются!