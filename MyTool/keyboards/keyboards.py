import sys
import urllib.request

from pathlib import Path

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
    kb.add(Text("/weather Kolkata"), color=KeyboardButtonColor.SECONDARY)
    
    kb.row()
    
    kb.add(Text("calc"), color=KeyboardButtonColor.SECONDARY)
    
    main = kb.get_json()
    
    bot.on.message(text="menu")(
        lambda m:
            m.answer("Panel of controls", keyboard=main))
    bot.on.message(text="guidelines")(
        lambda m:
            m.answer("No spam and advertisements"))
    bot.on.message(text="help")(
        lambda m:
            m.answer("Tap the start button to launch the bot"))
    bot.on.message(text="start")(
        lambda m:
            m.answer("Executing"))
    bot.on.message(regex=r"/weather ([A-Z]?[a-z]{2,16})")(
        lambda m, match: m.answer(
            urllib.request.urlopen(f"https://wttr.in/{match.group(1)}?format=3").read().decode("utf-8").strip()
        )
    )
    bot.on.message(text="calc")(
        lambda m:
            m.answer("Please type /calc and the calculation you did like to make")
    )


