import logging
import requests
from django.conf import settings

logger = logging.getLogger(__name__)


def send_telegram(message):
    if not settings.TELEGRAM_BOT_TOKEN or not settings.TELEGRAM_CHAT_ID:
        logger.info("Telegram не настроен: %s", message)
        return False
    try:
        response = requests.post(
            f"https://api.telegram.org/bot{settings.TELEGRAM_BOT_TOKEN}/sendMessage",
            data={"chat_id": settings.TELEGRAM_CHAT_ID, "text": message},
            timeout=5,
        )
        response.raise_for_status()
        return True
    except requests.RequestException:
        logger.exception("Ошибка отправки Telegram")
        return False
