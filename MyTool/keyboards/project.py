import sys
from pathlib import Path
sys.path.append(str(Path(__file__).parent.parent))
from vkbottle import Bot, Keyboard, KeyboardButtonColor, Text
from vkbottle.bot import Message
from asyncio import create_task as f
import requests as api


async def registerhandlers(bot: Bot):
    kb = Keyboard(one_time=False, inline=False)
    kb.add(Text("games", payload={"action": "category", "value": "games"}))
    kb.add(Text("education", payload={"action": "category", "value": "education"}))
    kb.add(Text("podcast", payload={"action": "category", "value": "podcast"}))
    kb.add(Text("design", payload={"action": "category", "value": "design"}))
    mainkb = kb.get_json()
    
    bot.on.message(text="menu")(
        lambda m:
            f(m.answer("Panel of controls. Pick a command. Don't spam", keyboard=mainkb))
    )
    bot.on.message(func=lambda m: (m.get_payload_json() or {}).get("action") == "category")(
        lambda m: (
            f(m.answer("You are in the waitlist. Coming soon. Advanced functions WIP"))
            if (category := (m.get_payload_json() or {}).get("value")) == "games"
            else (
            f(m.answer("Pick a subject (WIP). Advanced functions WIP"))
            if category == "education"
            else (
            f(m.answer("Advanced functions WIP.")))
            if category == "podcast"
            else (
            f(m.answer("Advanced functions WIP"))
            )
            )
        )
    )
    
    
