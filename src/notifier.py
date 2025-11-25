import logging
from typing import Optional

try:
    from telegram import Bot
    TELEGRAM_AVAILABLE = True
except Exception:
    TELEGRAM_AVAILABLE = False


class TelegramNotifier:
    def __init__(self, token: str, chat_id: str):
        if not TELEGRAM_AVAILABLE:
            logging.warning("python-telegram-bot not installed; telegram notifications disabled")
            self.bot = None
            return
        self.bot = Bot(token=token)
        self.chat_id = chat_id

    def send(self, text: str):
        if self.bot is None:
            logging.warning("Telegram bot not available; can't send message")
            return False
        self.bot.send_message(chat_id=self.chat_id, text=text)
        return True


class DummyNotifier:
    def send(self, text: str):
        # For local dev
        print("[NOTIFICATION]", text)
        return True
