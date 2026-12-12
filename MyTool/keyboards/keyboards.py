import sys
from pathlib import Path

sys.path.append(str(Path(__file__).parent.parent))

from vkbottle import Bot, Keyboard, Text, KeyboardButtonColor
from vkbottle.bot import Message
import bot_text
from utils.logger import logger

async def register_handlers(bot: Bot):
    kb = Keyboard(one_time=True, inline=False)
    kb.add(Text("guidelines"), color=KeyboardButtonColor.NEGATIVE)
    kb.add(Text("help"), color=KeyboardButtonColor.PRIMARY)
    kb.row()
    kb.add(Text("start"), color=KeyboardButtonColor.POSITIVE)
    main=kb.get_json()
    @bot.on.message(text="menu")
    async def menu(message: Message):
        await message.answer("Panel of controls", keyboard=main)
    @bot.on.message(text="guidelines")
    async def guidelines(message: Message):
        await message.answer("No spam and advertisements")
    @bot.on.message(text="help")
    async def help(message: Message):
        await message.answer("Tap the start button to launch the bot")
    @bot.on.message(text="start")
    async def start(message: Message):
        await message.answer("Executing")
