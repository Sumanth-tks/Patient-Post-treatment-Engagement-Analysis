import logging
from twilio.rest import Client
from twilio.base.exceptions import TwilioRestException
from twilio.request_validator import RequestValidator

from app.config import settings

logger = logging.getLogger(__name__)


class WhatsAppService:
    def __init__(self) -> None:
        self.client = Client(settings.twilio_account_sid, settings.twilio_auth_token)
        self.from_number = settings.twilio_whatsapp_from
        self.validator = RequestValidator(settings.twilio_auth_token)

    def _to_wa(self, number: str) -> str:
        number = number.strip().replace(" ", "").replace("-", "")
        if not number.startswith("+"):
            number = "+91" + number
        if not number.startswith("whatsapp:"):
            number = f"whatsapp:{number}"
        return number

    def _send(self, to: str, body: str, media_url: str | None = None) -> str | None:
        try:
            kwargs = {
                "from_": self.from_number,
                "to": self._to_wa(to),
                "body": body,
            }
            if media_url:
                kwargs["media_url"] = [media_url]
            msg = self.client.messages.create(**kwargs)
            logger.info("WhatsApp sent sid=%s to=%s", msg.sid, to)
            return msg.sid
        except TwilioRestException as e:
            logger.error("Twilio error to=%s: %s", to, e)
            return None

    def send_text(self, to: str, body: str) -> str | None:
        return self._send(to, body)

    def send_document(self, to: str, file_url: str, caption: str = "") -> str | None:
        return self._send(to, caption or "Please find your document attached.", file_url)

    def send_numbered_options(self, to: str, body: str, options: list[str]) -> str | None:
        numbered = "\n".join(f"{i+1}. {opt}" for i, opt in enumerate(options))
        full = f"{body}\n\n{numbered}\n\nReply with a number to select."
        return self._send(to, full)

    def send_discharge_bundle(
        self,
        to: str,
        patient_name: str,
        summary_url: str,
        invoice_url: str,
        appointment_str: str,
    ) -> None:
        self.send_text(
            to,
            f"Hello! Your discharge documents from *{settings.hospital_name}* are ready.\n\n"
            f"Patient: *{patient_name}*\n"
            f"Next Appointment: {appointment_str}\n\n"
            f"Your discharge summary and invoice are attached below.\n"
            f"Reply with any questions at any time.",
        )
        self.send_document(to, summary_url, f"Discharge Summary — {patient_name}")
        self.send_document(to, invoice_url, "Invoice — please check balance due")

    def send_feedback_request(self, to: str, patient_name: str) -> None:
        first = patient_name.split()[0]
        self.send_numbered_options(
            to,
            f"Hi {first}! How are you feeling after your discharge?\n"
            f"Please rate your experience at *{settings.hospital_name}*:",
            ["Poor", "Okay", "Good", "Excellent"],
        )

    def send_reschedule_offer(
        self,
        to: str,
        patient_name: str,
        doctor_name: str,
        missed_date: str,
        slots: list[str],
    ) -> None:
        first = patient_name.split()[0]
        self.send_numbered_options(
            to,
            f"Hi {first}, we noticed you missed your appointment with "
            f"*Dr. {doctor_name}* on {missed_date}. We hope you are doing well!\n\n"
            f"Would you like to reschedule? Available slots:",
            slots[:5],
        )

    def send_reminder(
        self,
        to: str,
        patient_name: str,
        doctor_name: str,
        department: str,
        scheduled_at: str,
        reminder_type: str,
    ) -> None:
        first = patient_name.split()[0]
        prefix = {
            "7d": f"Hi {first}! Just a friendly reminder —",
            "24h": f"Reminder for {first}:",
            "2h": f"Hi {first}! Your appointment is in 2 hours.",
        }.get(reminder_type, f"Reminder for {first}:")

        self.send_text(
            to,
            f"{prefix}\n\n"
            f"*Doctor:* Dr. {doctor_name}\n"
            f"*Department:* {department}\n"
            f"*Date & Time:* {scheduled_at}\n\n"
            f"Reply CONFIRM to confirm or RESCHEDULE to change.",
        )

    def send_urgency_alert(self, to: str) -> None:
        self.send_text(
            to,
            "We are concerned about what you have shared. "
            "Our medical team is being notified *immediately*.\n\n"
            f"Please call our emergency line: *{settings.hospital_emergency_number}*\n\n"
            "If this is a medical emergency, call *108* now.",
        )

    def send_complaint_ack(self, to: str, complaint_id: str) -> None:
        short_id = complaint_id[:8].upper()
        self.send_text(
            to,
            f"We have noted your concern. Your reference number is *#{short_id}*.\n"
            f"Our team will review and get back to you within 24 hours.\n"
            f"Thank you for helping us improve.",
        )

    def validate_request(self, url: str, params: dict, signature: str) -> bool:
        return self.validator.validate(url, params, signature)


_service: WhatsAppService | None = None


def get_whatsapp() -> WhatsAppService:
    global _service
    if _service is None:
        _service = WhatsAppService()
    return _service
