from asyncio import create_task
import sys
from pathlib import Path
from re import search, IGNORECASE, sub

sys.path.append(str(Path(__file__).parent.parent))

from vkbottle import Bot
from vkbottle.bot import Message
import bot_text
from utils.logger import logger


async def register_handlers(bot: Bot):
    bot.on.message(command="start")(
        lambda m:
            (logger.info(f"User {m.from_id}: called /start"), create_task(m.answer(bot_text.start)))[1]
    )
    bot.on.message(command="start2")(
        lambda m:
            (logger.info(f"User {m.from_id}: called /start2"), create_task(m.answer(bot_text.start2)))[1]
    )
    bot.on.message(command="help")(
        lambda m:
            (logger.info(f"User {m.from_id}: called /help"), create_task(m.answer(bot_text.help)))[1]
    )
    bot.on.message(text=["start", "help", "echo"])(
        lambda m:
            create_task(m.answer("Hello, I am a bot. How can I assist you? Use /help to see available commands."))
    )
    bot.on.message(payload={"action": "help"})(
        lambda m:
            create_task(m.reply("Here are the available commands: /start, /help"))
    )
    bot.on.message(action="chat_invite_user")(
        lambda m:
            create_task(m.answer("You have been invited to the chat. Welcome!"))
    )

    @bot.on.message(payload={"action": "rus"})
    async def show_rus(m: Message):
        await m.answer("Вы выбрали русский язык. Как я могу вам помочь? Используйте /help, чтобы увидеть доступные команды.")
        await m.answer("Без спама и рекламы")

    blocked_words = ["spam", "advertisement", "link_placeholder"]
    bot.on.message()(
        lambda m:
            create_task(
                create_task(m.answer("Your message contains inappropriate language or links."))
            )
            if search(r"(join|spam|advertisement|https://)")
            else None
    )
    bot.on.message(func=lambda m: bool(search(r"\s?([bб][aа][nн])\s?", m.text or "", IGNORECASE)))(
        lambda m:
            create_task(m.answer("Your message contains dishonorable content."))
    )
    bot.on.message()(
        lambda m: (
            print(f"New notification 📣\nТекст: {m.text}\nСырые вложения: {m.attachments}"),
            None if (m.text and m.text.startswith("/")) else (
                (
                    (logger.info(f"Retrieved Markdown message from {m.from_id}"), create_task(m.answer(f"{bot_text.echo}: {m.text}. Gotcha")))[1]
                    if m.text else create_task(m.answer("I am waiting for rich data. Formats: MD/IMG"))
                )
                if not m.attachments else next(
                    (
                        create_task(m.answer(f"Received {getattr(att.type, 'value', att.type)}"))
                        for att in m.attachments
                        if getattr(att.type, "value", att.type) in ("photo", "sticker", "doc")
                    ),
                    None
                )
            )
        )[1]
    )
    bot.on.message(text="/calc <expr>")(
        lambda m, expr: (
            f(m.answer(f"Result: {eval(expr)}")),
            f(m.answer("Do not abuse /calc in accordance of the guidelines. Please report the user immediately, this could result to: stealing passwords of the owner, opening any app, finding the API key. If any of these actions are done then please warn the owner to STOP the bot for ~2 minutes or report the user. Safe mode will be released in 2027."))
        )
    )


