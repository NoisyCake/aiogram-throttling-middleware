from aiogram import Bot
from aiogram.types import InputRichMessage


class ActionsService:
    async def atm_send_message(
        self, bot: Bot,
        message: str | None = None,
        rich_message: InputRichMessage | None = None
    ):
        pass
    
    
    async def send_message(
        self, bot: Bot, user_tg_id: int,
        message: str | None = None,
        rich_message: InputRichMessage | None = None
    ):
        if message is not None:
            await bot.send_message(
                chat_id=user_tg_id,
                text=message,
            )
        elif rich_message is not None:
            await bot.send_rich_message(
                chat_id=user_tg_id,
                rich_message=rich_message
            )
        else:
            raise ValueError(
                "Either 'message' or 'rich_message' must be provided"
            )


actions = ActionsService()