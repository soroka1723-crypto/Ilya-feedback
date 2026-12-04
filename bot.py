
import json
import os
import time
import urllib.request
import urllib.parse
from datetime import datetime, timezone, timedelta

TOKEN = os.environ["BOT_TOKEN"]
ADMIN = os.getenv("ADMIN_CHAT_ID", "@ksskkskwwk")

API = f"https://api.telegram.org/bot{TOKEN}/"

MSK = timezone(timedelta(hours=3))
START_HOUR = 9
END_HOUR = 19

INSTRUCTION = (
    "🇷🇺 Отправляйте сюда только свои отзывы. "
    "Перед отправкой замазывайте свой ник.\n\n"
    "🇬🇧 Send only your feedback here. "
    "Please blur your username before sending.\n\n"
    "🇸🇦 أرسلوا آراءكم فقط هنا، "
    "يرجى إخفاء اسم المستخدم قبل الإرسال.\n\n"
    "🇨🇳 请只在这里发送您的反馈。"
    "发送前请遮挡您的用户名。"
)

SUCCESS = (
    "✅ Отзыв отправлен!\n"
    "✅ Feedback sent!\n"
    "✅ تم إرسال رأيك!\n"
    "✅ 反馈已发送！"
)

def api(method, data):
    body = urllib.parse.urlencode(data).encode()
    req = urllib.request.Request(API + method, data=body)
    with urllib.request.urlopen(req, timeout=35) as response:
        return json.loads(response.read())

def msk_now():
    return datetime.now(MSK)

def working_hours():
    now = msk_now()
    return START_HOUR <= now.hour < END_HOUR

def wait_until_open():
    while not working_hours():
        now = msk_now()
        if now.hour >= END_HOUR:
            target = now.replace(
                hour=START_HOUR, minute=0, second=0, microsecond=0
            ) + timedelta(days=1)
        else:
            target = now.replace(
                hour=START_HOUR, minute=0, second=0, microsecond=0
            )

        seconds = max(1, (target - now).total_seconds())
        print(f"Закрыто. Следующий запуск: {target}", flush=True)
        time.sleep(min(seconds, 300))

def send_text(chat_id, text):
    return api("sendMessage", {
        "chat_id": chat_id,
        "text": text
    })

def handle(message):
    chat_id = message["chat"]["id"]
    text = message.get("text", "")

    if text.startswith("/start") or text.startswith("/help"):
        send_text(chat_id, INSTRUCTION)
        return

    if "photo" in message:
        result = api("copyMessage", {
            "chat_id": ADMIN,
            "from_chat_id": chat_id,
            "message_id": message["message_id"]
        })

        if result.get("ok"):
            send_text(chat_id, SUCCESS)
        else:
            print("Не удалось переслать фото", flush=True)
        return

    send_text(chat_id, INSTRUCTION)

def main():
    print("Ilya Feedback запущен", flush=True)
    offset = None

    while True:
        wait_until_open()

        try:
            params = {
                "timeout": 25,
                "allowed_updates": json.dumps(["message"])
            }
            if offset is not None:
                params["offset"] = offset

            result = api("getUpdates", params)

            if not result.get("ok"):
                raise RuntimeError(result)

            for update in result.get("result", []):
                offset = update["update_id"] + 1

                if not working_hours():
                    break

                message = update.get("message")
                if message:
                    try:
                        handle(message)
                    except Exception as error:
                        print("Ошибка обработки:", error, flush=True)

        except Exception as error:
            print("Ошибка API:", error, flush=True)
            time.sleep(5)

if __name__ == "__main__":
    main()

