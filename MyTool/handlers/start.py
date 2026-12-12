from email import message
from logging import log
import sys
from pathlib import Path
from re import search

sys.path.append(str(Path(__file__).parent.parent))

from vkbottle import Bot
from vkbottle.bot import Message
import bot_text
from utils.logger import logger

async def register_handlers(bot: Bot):
    @bot.on.message(command='start')
    async def start_handler(message: Message):
        logger.info(f'User {message.from_id}: called /start')
        await message.answer(bot_text.start)

    @bot.on.message(command='help')
    async def help_handler(message: Message):
        logger.info(f'User {message.from_id}: called /help')
        await message.answer(bot_text.help)

    @bot.on.message()
    async def media(message: Message):
        print('New notification 📣')
        print('Текст: ', message.text)
        print('Сырые вложения: ', message.attachments)
        if message.text and message.text.startswith("/"):
            return
        if not message.attachments:
            if message.text:
                logger.info("Retrieved Markdown message from ", message.from_id)
                await message.answer(f"{bot_text.echo}: {message.text}. Gotcha")
                logger.info("Sent signal GOTCHA.")
            else:
                await message.answer("I am waiting for rich data. Formats: MD/IMG")
            return
        photo=None
        sticker=None
        doc=None
        for i in message.attachments:
            if i.type=="photo" or i.type.value=="photo":
                photo=i.photo
                break
            elif i.type=="sticker" or i.type.value=="sticker":
                sticker=i.sticker
                break
            elif i.type=="doc" or i.type.value=="doc":
                doc=i.doc
                break
    @bot.on.message(text=["start", "help", "echo"])
    async def help(message: Message):
        await message.answer("Hello, I am a bot. How can I assist you? Use /help to see available commands.")
    @bot.on.message(payload={"action": "rus"})
    async def show_rus(message: Message):
        await message.answer("Вы выбрали русский язык. Как я могу вам помочь? Используйте /help, чтобы увидеть доступные команды.")
        await message.answer("Без спама и рекламы")
    slur=["fuck", "bitch", "asshole", "damn", "shit", "bastard", "dick", "piss", "crap", "slut", "whore", "cunt", "fag", "nigger", "invite", "join"]
    def hasBadWords(message: Message):
        text=(message.text or "").lower()
        return any(word in text for word in slur)
    @bot.on.message(func=hasBadWords)
    async def bad_word_handler(message: Message):
        await message.answer("Your message contains inappropriate language.")
    @bot.on.message(action="chat_invite_user")
    async def chat_invite_user_handler(message: Message):
        await message.answer("You have been invited to the chat. Welcome!")
    @bot.on.message(payload={"action": "help"})
    async def help(message: Message):
        await message.reply("Here are the available commands: /start, /help")
    @bot.on.message()
    async def respect(message: Message):
        if search(r"((b|B|б|Б)(a|A|а|А)(n|N|н|Н))", message.text):
            await message.answer("Your message contains dishonorable content.")
    @bot.on.message(command='start2')
    async def start2_handler(message: Message):
        logger.info(f'User {message.from_id}: called /start2')
        await message.answer(bot_text.start2)
