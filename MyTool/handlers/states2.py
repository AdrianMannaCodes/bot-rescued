import sys
from pathlib import Path

sys.path.append(str(Path(__file__).parent.parent))

from vkbottle import Bot, BaseStateGroup
from vkbottle.bot import Message
import bot_text
from utils.logger import logger

async def register_handlers(bot: Bot):
    class ztates(BaseStateGroup):
        NAME = "name"
        AGE = "age"
        CITY = "city"
        COUNTRY = "country"
        HOBBY = "hobby"
    @bot.on.message(text="start")
    async def promptStarter(message: Message):
        await bot.state_dispenser.set(message.peer_id, ztates.NAME)
        await message.answer("Hello! Let's get started. What's your name?")
    @bot.on.message(state=ztates.NAME)
    async def named(message: Message):
        await bot.state_dispenser.set(message.peer_id, ztates.AGE, name=message.text)
        await message.answer(f"Nice to meet you, {message.text}! How old are you?")
    @bot.on.message(state=ztates.AGE)
    async def aged(message: Message):
        await bot.state_dispenser.set(message.peer_id, ztates.CITY, name=message.text, age=message.text)
        await message.answer(f"Got it! You're {message.text} years old. Where do you live?")
    @bot.on.message(state=ztates.CITY)
    async def learnedCity(message: Message):
        data=message.state_peer.payload
        name=data["name"]
        age=data["age"]
        city=data["city"]
        await message.answer(f"Thanks for the info, {name}! You're {age} and live in {city}. In which country is {city} located?")
        await message.answer("This info will not affect your experience with the bot. You can continue using it as usual.")
        await bot.state_dispenser.delete(message.peer_id)
    async def learnedCountry(message: Message):
        data=message.state_peer.payload
        name=data["name"]
        age=data["age"]
        city=data["city"]
        country=message.text
        await bot.state_dispenser.set(message.peer_id, ztates.HOBBY, name=name, age=age, city=city, country=country)
        await message.answer(f"Thanks for the info, {name}! You're {age}, live in {city}, {country}. What is your favorite hobby?")
    async def learnedHobby(message: Message):
        data=message.state_peer.payload
        name=data["name"]
        age=data["age"]
        city=data["city"]
        country=data["country"]
        hobby=message.text
        await message.answer(f"Thanks for the info, {name}! You're {age}, live in {city}, {country}, and your favorite hobby is {hobby}.")
        await message.answer("This info will not affect your experience with the bot. You can continue using it as usual.")
        await bot.state_dispenser.delete(message.peer_id)