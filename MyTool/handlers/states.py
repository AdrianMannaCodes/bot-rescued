import sys
from pathlib import Path

sys.path.append(str(Path(__file__).parent.parent))

from asyncio import create_task as f
from vkbottle import Bot, BaseStateGroup
from vkbottle.bot import Message
import bot_text
from utils.logger import logger

class ztates(BaseStateGroup):
    NAME = "name"
    AGE = "age"
    CITY = "city"

async def register_handlers(bot: Bot):
    bot.on.message(text="start")(
        lambda m: f(bot.state_dispenser.set(m.peer_id, ztates.NAME))
        and f(m.answer("Hello! Let's get started. What's your name?"))
    )

    bot.on.message(state=ztates.NAME)(
        lambda m: f(bot.state_dispenser.set(m.peer_id, ztates.AGE, name=m.text))
        and f(m.answer(f"Nice to meet you, {m.text}! How old are you?"))
    )

    bot.on.message(state=ztates.AGE)(
        lambda m: f(bot.state_dispenser.set(m.peer_id, ztates.CITY, name=m.state_peer.payload["name"], age=m.text))
        and f(m.answer(f"Got it! You're {m.text} years old. Where do you live?"))
    )

    bot.on.message(state=ztates.CITY)(
        lambda m: (
            f(m.answer(f"Thanks for the info, {m.state_peer.payload['name']}! You're {m.state_peer.payload['age']} and live in {m.text}.")),
            f(m.answer("This info will not affect your experience with the bot. You can continue using it as usual.")),
            f(bot.state_dispenser.delete(m.peer_id)),
        )
    )
