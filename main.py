import json
import os
import hmac
import requests
from fastapi import FastAPI, Request, HTTPException
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles

BOT_TOKEN = os.getenv("BOT_TOKEN", "").strip()
APP_URL = os.getenv("APP_URL", "").strip().rstrip("/")
WEBHOOK_SECRET = os.getenv("WEBHOOK_SECRET", "").strip()
ADMIN_ID = os.getenv("ADMIN_ID", "").strip()
STATS_FILE = "bot_stats.json"
API = f"https://api.telegram.org/bot{BOT_TOKEN}"
def save_stat(message, command, result="команда"):
    try:
        with open(STATS_FILE, "r", encoding="utf-8") as file:
            stats = json.load(file)
    except (FileNotFoundError, json.JSONDecodeError):
        stats = []

    user = message.get("from", {})

    stats.append({
        "user_id": user.get("id"),
        "username": user.get("username", "без username"),
        "command": command,
        "result": result,
        "date": message.get("date")
    })

    with open(STATS_FILE, "w", encoding="utf-8") as file:
        json.dump(stats, file, ensure_ascii=False, indent=2)

app = FastAPI(title="GemrenVPN")
app.mount("/static", StaticFiles(directory="static"), name="static")

def telegram(method: str, payload: dict):
    if not BOT_TOKEN:
        raise RuntimeError("BOT_TOKEN is not configured")

    response = requests.post(
        f"{API}/{method}",
        json=payload,
        timeout=20
    )

    data = response.json()

    if not response.ok or not data.get("ok"):
        raise RuntimeError(
            f"Telegram API error ({response.status_code}): "
            f"{data.get('description', 'Unknown error')}"
        )

    return data

@app.on_event("startup")
def configure_telegram():
    # Automatically register the webhook and Mini App menu button on deploy.
    if BOT_TOKEN and APP_URL:
        webhook_url = f"{APP_URL}/webhook"
        telegram("setWebhook", {
            "url": webhook_url,
            "secret_token": WEBHOOK_SECRET or None,
            "allowed_updates": ["message"]
        })
        telegram("setChatMenuButton", {
            "menu_button": {
                "type": "web_app",
                "text": "Открыть VPN",
                "web_app": {"url": APP_URL}
            }
        })

@app.get("/")
def index():
    return FileResponse("static/index.html")

@app.get("/health")
def health():
    return {"ok": True, "service": "GemrenVPN"}

@app.post("/webhook")
async def webhook(request: Request):
    if WEBHOOK_SECRET:
        received = request.headers.get("X-Telegram-Bot-Api-Secret-Token", "")
        if not hmac.compare_digest(received, WEBHOOK_SECRET):
            raise HTTPException(status_code=403, detail="Invalid webhook secret")

    update = await request.json()
    message = update.get("message") or {}
    text = (message.get("text") or "").strip()
    chat = message.get("chat") or {}
    chat_id = chat.get("id")

    command = text.split(" ", 1)[0].split("@")[0]
    sender_id = str(message.get("from", {}).get("id", ""))

    if command == "/stats" and chat.get("type") == "private":
        if sender_id != ADMIN_ID:
            return {"ok": True}

        try:
            with open(STATS_FILE, "r", encoding="utf-8") as file:
                stats = json.load(file)
        except (FileNotFoundError, json.JSONDecodeError):
            stats = []

        lines = ["📊 Статистика GemrenVPN", f"Всего действий: {len(stats)}", ""]

        for item in stats[-20:]:
            lines.append(
                f"@{item.get('username')} | ID: {item.get('user_id')} | "
                f"{item.get('command')} | {item.get('result')}"
            )

        telegram("sendMessage", {
            "chat_id": chat_id,
            "text": "\n".join(lines)[:4000]
        })
        return {"ok": True}
    if chat_id and text.split(" ", 1)[0].split("@")[0] == "/start":
        keyboard = {
            "inline_keyboard": [[{
                "text": "🚀 Купить / Получить VPN",
                "web_app": {"url": APP_URL}
            }]]
        }
        telegram("sendMessage", {
            "chat_id": chat_id,
            "text": "Добро пожаловать в бот ЛУЧШЕГО бесплатного VPN созданного на WARP😎\n\n(Мы не пользуемся генераторами, а все кфг вручную).\n\nКупить или получить впн внизу",
            "reply_markup": keyboard
        })
    
    if chat_id and text.split(" ", 1)[0].split("@")[0] == "/promo":
        telegram("sendMessage", {
            "chat_id": chat_id,
            "text": "Эта команда для ввода промокодов. Промокоды раздают в тгк: @gemrenvpn\n\nШаблон для ввода /promo_промокод"
        })

    if chat_id and text == "/promo_2AKTIVL1MVPN123":
        user_id = str(message.get("from", {}).get("id", ""))

        try:
            with open("promo_data.json", "r", encoding="utf-8") as file:
                promo_data = json.load(file)
        except (FileNotFoundError, json.JSONDecodeError):
            promo_data = {"activated": []}

        if user_id in promo_data["activated"]:
            save_stat(message, "/promo_2AKTIVL1MVPN123", "уже активирован")
            telegram("sendMessage", {
                "chat_id": chat_id,
                "text": "Ты уже активировал этот промокод."
            })

        elif len(promo_data["activated"]) >= 3:
            save_stat(message, "/promo_2AKTIVL1MVPN123", "лимит исчерпан")
            telegram("sendMessage", {
                "chat_id": chat_id,
                "text": "Активации окончены."
            })

        else:
            promo_data["activated"].append(user_id)

            with open("promo_data.json", "w", encoding="utf-8") as file:
                json.dump(promo_data, file)

            save_stat(message, "/promo_2AKTIVL1MVPN123", "успешно активирован")
            telegram("sendMessage", {
                "chat_id": chat_id,
                "text": "Чтобы получить Limited VPN напиши @MrGemren это сообщение: LVPN1ORIWIN"
            })
    
    secret_promos = {
        "/promo_GSECR3T1VPNEMREN": {
            "message": "Вы ввели успешно промокод! Чтобы получить конфиг напишите в @gemrenpredbot это: FrESCRET7PM (Бот может ответить не сразу от нескольких минут до нескольких часов)"
        },
        "/promo_r34llimvpn": {
            "message": "Вы ввели успешно промокод! Чтобы получить конфиг напишите в @gemrenpredbot это: L1MPPN111 (Бот может ответить не сразу от нескольких минут до нескольких часов)"
        },
        "/promo_ADM1N1PNG3M": {
            "message": "Вы ввели успешно промокод! Чтобы получить конфиг напишите в @gemrenpredbot это: L3GADM1NPPN (Бот может ответить не сразу от нескольких минут до нескольких часов)"
        }
    }

    command = text.split(" ", 1)[0].split("@")[0]
    user_id = str(message.get("from", {}).get("id", ""))
    
    if text.startswith("/") and command != "/promo_2AKTIVL1MVPN123":
        if command not in secret_promos:
            save_stat(message, command)

    if chat_id and command in secret_promos and user_id:
        promo_file = "secret_promos.json"

        try:
            with open(promo_file, "r", encoding="utf-8") as file:
                promo_data = json.load(file)
        except (FileNotFoundError, json.JSONDecodeError):
            promo_data = {}

        activated = promo_data.get(command, [])

        if user_id in activated:
            reply = "Ты уже активировал этот промокод."
            result = "уже активирован"

        elif len(activated) >= 2:
            reply = "Активации окончены."
            result = "лимит исчерпан"

        else:
            activated.append(user_id)
            promo_data[command] = activated

            with open(promo_file, "w", encoding="utf-8") as file:
                json.dump(promo_data, file, ensure_ascii=False)

            reply = secret_promos[command]["message"]
            result = "успешно активирован"

        save_stat(message, command, result)

        telegram("sendMessage", {
            "chat_id": chat_id,
            "text": reply
        })
    return {"ok": True}
