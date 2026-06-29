from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel

from app.config import settings
from app.services.whatsapp_service import process_whatsapp_command, send_whatsapp

router = APIRouter(prefix="/whatsapp", tags=["whatsapp"])


class WebhookPayload(BaseModel):
    number: str | None = None
    from_: str | None = None
    text: str | None = None
    pushName: str | None = None
    key: dict | None = None
    message: dict | None = None


class SendMessageRequest(BaseModel):
    to: str
    message: str


@router.post("/webhook")
async def whatsapp_webhook(payload: dict):
    number = None
    text = None

    if payload.get("key"):
        number = payload["key"].get("remoteJid", "")
        number = number.split("@")[0]
    elif payload.get("from_"):
        number = payload["from_"]
    elif payload.get("number"):
        number = payload["number"]

    if payload.get("message"):
        text = payload["message"].get("conversation", "")
    elif payload.get("text"):
        text = payload["text"]

    if not number or not text:
        return {"status": "ignored"}

    admin_numbers = [n.strip() for n in settings.WHATSAPP_ADMIN_NUMBERS.split(",") if n.strip()]
    if number not in admin_numbers:
        await send_whatsapp(number, "Você não tem permissão para usar este bot.")
        return {"status": "unauthorized"}

    response = await process_whatsapp_command(number, text)
    await send_whatsapp(number, response)
    return {"status": "ok"}


@router.post("/send")
async def send_message(data: SendMessageRequest):
    if not settings.EVOLUTION_API_KEY:
        raise HTTPException(400, "Evolution API não configurada")
    await send_whatsapp(data.to, data.message)
    return {"status": "sent"}
