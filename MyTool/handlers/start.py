from email import message
from logging import log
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
        lambda m: (logger.info(f"User {m.from_id}: called /start"), m.answer(bot_text.start))[1]
    )
    bot.on.message(command="start2")(
        lambda m: (logger.info(f"User {m.from_id}: called /start2"), m.answer(bot_text.start2))[1]
    )
    bot.on.message(command="help")(
        lambda m: (logger.info(f"User {m.from_id}: called /help"), m.answer(bot_text.help))[1]
    )
    bot.on.message(text=["start", "help", "echo"])(
        lambda m: m.answer("Hello, I am a bot. How can I assist you? Use /help to see available commands.")
    )
    bot.on.message(payload={"action": "help"})(
        lambda m: m.reply("Here are the available commands: /start, /help")
    )
    bot.on.message(action="chat_invite_user")(
        lambda m: m.answer("You have been invited to the chat. Welcome!")
    )
    @bot.on.message(payload={"action": "rus"})
    async def show_rus(m: Message):
        await m.answer("Вы выбрали русский язык. Как я могу вам помочь? Используйте /help, чтобы увидеть доступные команды.")
        await m.answer("Без спама и рекламы")
    slur=["fuck", "bitch", "asshole", "damn", "shit", "bastard", "dick", "piss", "crap", "slut", "whore", "cunt", "fag", "nigger", "invite", "join"]
    bot.on.message(func=lambda m: any(w in (m.text or "").lower() for w in slur))(
        lambda m: m.answer("Your message contains inappropriate language.")
    )
    bot.on.message(func=lambda m: bool(search(r"[bб][aа][nн]", m.text or "", IGNORECASE)))(
        lambda m: m.answer("Your message contains dishonorable content.")
    )
    bot.on.message()(
        lambda m: (
            print(f"New notification 📣\nТекст: {m.text}\nСырые вложения: {m.attachments}"),
            None if (m.text and m.text.startswith("/")) else (
                (
                    (logger.info(f"Retrieved Markdown message from {m.from_id}"), m.answer(f"{bot_text.echo}: {m.text}. Gotcha"))[1]
                    if m.text else m.answer("I am waiting for rich data. Formats: MD/IMG")
                )
                if not m.attachments else next(
                    (
                        m.answer(f"Received {getattr(att.type, 'value', att.type)}")
                        for att in m.attachments
                        if getattr(att.type, "value", att.type) in ("photo", "sticker", "doc")
                    ),
                    None
                )
            )
        )[1]
    )
    bot.on.message()(
        lambda m:
            m.reply(f"Result: {eval(sub(r'/calc\s?', '', m.text))})")
            if search(r"^/calc (\d(\.\d+)*)+[+\-*/](\d(\.\d)*)+([\+\-\*/](\d(\.\d)*)+)*$", m.text or "")
            else None
    )
