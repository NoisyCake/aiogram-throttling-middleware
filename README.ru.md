<div align="center" markdown>

<p align="center">
    <a href="https://github.com/NoisyCake/aiogram-throttling-middleware/blob/main/README.md"><u><b>ENGLISH</b></u></a> •
    <a href="https://github.com/NoisyCake/aiogram-throttling-middleware/blob/main/README.ru.md"><u><b>РУССКИЙ</b></u></a>
</p>

# aiogram-throttling-middleware

Данный пакет содержит готовую мидлварь для тротлинга апдейтов бота на Aiogram.
</div>

## Преимущества

- Тротлинг по окнам, количество, размеры, лимиты и другие параметры которых устанавливаются при инициализации
- Поддержка нескольких ботов: лимиты считаются отдельно для каждого бота при общем `Dispatcher` или Redis-сервере
- Кастомные действия при достижении лимитов окон
- Белый список пользователей, к которым не будет применён тротлинг
- Возможность выбрать `dict` или `redis` хранилище для работы мидлвари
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
pip install "aiogram-throttling-middleware[redis]"
```

Или:

```bash
uv add "aiogram-throttling-middleware[redis]"
```

## Как это работает

Внутреннее устройство довольно тривиально. Для каждого пользователя, отправившего апдейт боту, мидлварь создаёт окна. Если в пределах существования окна (`size`) пользователь отправил апдейтов больше `limit`, мидлварь отбрасывает дальнейшие апдейты в течение `mute_duration`. Если пользователь повторно отправил апдейт до окончания `mute_duration`, в зависимости от `extend_mute`, мидлварь будет начинать отсчёт `mute_duration` заново или не делать ничего.

Более подробные описания всех возможностей представлены ниже. Значения по умолчанию и возникающие исключения описаны непосредственно в докстрингах содержимого пакета.

## Использование

Создавать экземпляр мидлвари необходимо в работающем async loop. Лучше всего делать это непосредственно при подключении мидлварей в функции `main`.

Начинающие могут воспользоваться конструктором `simple`, который содержит простые для осознания параметры и, вероятно, идеален для 90% кейсов простых ботов. `simple` создаёт два окна: `short` (1 секунда, лимит 3) против активного спама и `long` (10 секунд, лимит 8) против медленного флуда.

Все значения можно изменить через параметры `short_size`, `short_limit`, `long_size` и `long_limit`. В `message_on_long_limit_hit` можно передать сообщение (`str` или `InputRichMessage`), которое пользователь получит, когда попадёт в мут по второму окну:

```python
ThrottlingMiddleware.simple(message_on_long_limit_hit="Throttling")
```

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
    
    dp.update.middleware(ThrottlingMiddleware.simple())
    
    await dp.start_polling(bot)


if __name__ == "__main__":
    asyncio.run(main())
```

![usage](https://raw.githubusercontent.com/NoisyCake/aiogram-throttling-middleware/main/docs/images/usage.png)

## Продвинутое использование

### Windows

Мидлварь поддерживает произвольное количество окон, каждое из которых обладает своим размером, лимитом на апдейты, длительностью мута, возможностью продления мута и действием, которое выполняется при достижении лимита.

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
> Совет для начинающих: оставьте окна по умолчанию, протестируйте работу мидлвари и измените их при необходимости.

#### Actions

Каждое окно может выполнять переданное ему действие в момент, когда пользователь попадает в мут.

Чтобы создать свой `Action`, необходимо описать класс, наследуемый от класса `BaseAction` текущего пакета, и определить в нём функцию `perform_action` с параметром `context: Context`.

В пакет уже включён следующий `SendMessageAction` для отправки сообщения пользователю.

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

`context` будет содержать три атрибута, к которым можно обращаться внутри `perform_action`: `bot: aiogram.Bot` — инстанс созданного Aiogram бота, которому пришёл апдейт, `update: Update` — Aiogram-объект пришедшего апдейта и `event_context: EventContext` — дополнительный контекст апдейта: [исходник](https://github.com/aiogram/aiogram/blob/dev-3.x/aiogram/dispatcher/middlewares/user_context.py).

### Белый список пользователей

Чтобы тротлинг не применялся к пользователям с определёнными Telegram-ID, нужно указать эти ID в аргументе `bypass_user_ids`.

```python
ThrottlingMiddleware(bypass_user_ids=[111111111, 222222222])
```

### Хранилище мидлвари

`aiogram-throttling-middleware` поддерживает два вида хранилища для внутреннего использования: `dict`-based и `redis`.

Рекомендуется использовать именно `redis` (а именно его асинхронный клиент), поскольку он самостоятельно справляется с очисткой памяти.

```python
from redis.asyncio import Redis


ThrottlingMiddleware(redis=Redis())
```

`dict`-based хранилище использует Python-словари (`dict`) для отслеживания количества апдейтов внутри окон. Очистка словаря происходит с помощью фонового цикла.

### Фильтр апдейтов

Мидлварь тротлит только те апдейты, которые были переданы ей при создании.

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