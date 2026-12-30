import os
import hmac
import requests
from fastapi import FastAPI, Request, HTTPException
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles

BOT_TOKEN = os.getenv("BOT_TOKEN", "").strip()
APP_URL = os.getenv("APP_URL", "").strip().rstrip("/")
WEBHOOK_SECRET = os.getenv("WEBHOOK_SECRET", "").strip()
API = f"https://api.telegram.org/bot{BOT_TOKEN}"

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
    return {"ok": True}
