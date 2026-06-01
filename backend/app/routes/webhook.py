import logging
from urllib.parse import urlencode

from fastapi import APIRouter, Request, Response, Form
from fastapi.responses import PlainTextResponse

from app.services.conversation_manager import handle_inbound
from app.services.whatsapp import get_whatsapp
from app.database import postgres as db

router = APIRouter(tags=["webhook"])
logger = logging.getLogger(__name__)


@router.post("/webhook/whatsapp")
async def whatsapp_webhook(request: Request):
    """Twilio sends POST with application/x-www-form-urlencoded."""
    try:
        form = await request.form()
        params = dict(form)

        from_raw = params.get("From", "")
        phone = from_raw.replace("whatsapp:", "").strip()
        body = params.get("Body", "").strip()
        message_sid = params.get("MessageSid", "")

        logger.info("Inbound WA from=%s body=%s sid=%s", phone, body[:60], message_sid)

        if not phone or not body:
            return Response(status_code=200)

        # Signature validation skipped for sandbox/demo
        wa = get_whatsapp()

        # Handle in process (sync is fine for demo; move to Celery task for scale)
        handle_inbound(phone, body)

    except Exception as e:
        logger.exception("Webhook error: %s", e)

    # Twilio expects empty 200
    return Response(status_code=200)


@router.get("/media/{bucket}/{filename}")
def serve_media(bucket: str, filename: str):
    """Proxy MinIO PDFs to public internet so Twilio can fetch them."""
    import boto3
    from botocore.client import Config
    from fastapi.responses import StreamingResponse
    from app.config import settings

    client = boto3.client(
        "s3",
        endpoint_url=f"http://{settings.minio_endpoint}",
        aws_access_key_id=settings.minio_root_user,
        aws_secret_access_key=settings.minio_root_password,
        config=Config(signature_version="s3v4"),
        region_name="us-east-1",
    )
    try:
        obj = client.get_object(Bucket=bucket, Key=filename)
        return StreamingResponse(
            obj["Body"],
            media_type="application/pdf",
            headers={"Content-Disposition": f"inline; filename={filename}"},
        )
    except Exception as e:
        logger.error("Media serve error: %s", e)
        return Response(status_code=404)
