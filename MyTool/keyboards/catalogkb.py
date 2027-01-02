import sys
from pathlib import Path
sys.path.append(str(Path(__file__).parent.parent))
from vkbottle import Bot, Keyboard, KeyboardButtonColor, Text
from vkbottle.bot import Message
from asyncio import create_task as f
from vkbottle import BaseStateGroup as State
import requests as api

warning = "Coming soon. You can set up commands manually with /newenv if you'd like to use early (note: text only)."

class input(State):
    None
    
async def register_handlers(bot: Bot):
    KBENV = [
        "games", "education", "podcast", "design", "vklambda_help", "dog", "weather"
    ]
    kb = Keyboard()
    
    for i in KBENV:
        counter = KBENV.index(i)+1
        if counter % 2 == 1 and i != KBENV[-1]:
            kb.add(Text(i, payload={"action": "category", "value": i}))
        elif i == KBENV[-1]:
            kb.row()
            kb.add(Text(i, payload={"action": "category", "value": i}))
        else:
            kb.add(Text(i, payload={"action": "category", "value": i}))
            kb.row()
    kb.row()
    kb.add(Text("back"), color=KeyboardButtonColor.NEGATIVE)
    MAINKB = kb.get_json()
    @bot.on.message(text=["hello", "Hello"])
    async def on_greet(message: Message):
        await message.answer("Pick an action", keyboard=MAINKB)
        
    bot.on.message(func=lambda m: (m.get_payload_json() or {}).get("action") == "category")(
    lambda m: (
        f(m.answer(warning))
        if (category := (m.get_payload_json() or {}).get("value")) == "games"
        else (
            f(m.answer(warning))
            if category == "education"
            else (
                f(m.answer(warning))
                if category == "podcast"
                else (
                    f(m.answer(warning))
                    if category == "design"
                    else (
                        f(m.answer(warning))
                        if category == "vklambda_help"
                        else (
                            f(m.answer(f"{api.get('https://dog.ceo/api/breeds/image/random').json()['message']}"))
                            if category == "dog"
                            else (
                                f(m.answer(f"{api.get('https://wttr.in/kolkata?format=4').text}"))
                                if category == "weather"
                                else None
                                )
                            )
                        )
                    )
                )
            )
        )
    )
