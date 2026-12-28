import sys
from pathlib import Path
sys.path.append(str(Path(__file__).parent.parent))
from vkbottle import Bot, Keyboard, KeyboardButtonColor, Text
from vkbottle.bot import Message
from asyncio import create_task as f


    

async def register_handlers(bot: Bot):
    KBENV = [
        "games", "education", "podcast", "design", "expirements"
    ]
    kb = Keyboard()
    for i in KBENV:
        kb.add(Text(i))
    kb.row()
    kb.add(Text("back"), color=KeyboardButtonColor.NEGATIVE)
    MAINKB = kb.get_json()
    @bot.on.message(text=["hello", "Hello"])
    async def on_greet(message: Message):
        await message.answer("Pick an action", keyboard=MAINKB)
    
    
