-import sys
from pathlib import Path

sys.path.append(str(Path(__file__).parent.parent))

from vkbottle import Bot
from vkbottle.bot import Message
import bot_text
from utils.logger import logger

async def register_handlers(bot: Bot):
    @bot.on.message(text='<text>')
    async def echo_handler(message: Message, text):
        text = message.text
        if text.startwith('/'):
            return
        logger.info(f'Received from {message.from_id}: {text[50]}')
        responce = f'{bot_text.echo}{text}'
        await message.answer(responce)
        logger.info(f'Replied to {message.from_id}')
