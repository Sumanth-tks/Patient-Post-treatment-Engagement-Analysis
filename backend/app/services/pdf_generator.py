"""
PDF generation using fpdf2 — pure Python, no WeasyPrint/Cairo dependencies.
"""
import io
import logging
from datetime import datetime
from pathlib import Path

import boto3
from botocore.client import Config
from botocore.exceptions import ClientError
from fpdf import FPDF

from app.config import settings

logger = logging.getLogger(__name__)

BUCKET_SUMMARIES = "discharge-summaries"
BUCKET_INVOICES  = "invoices"

# ── MinIO client ──────────────────────────────────────────────

def _get_minio():
    return boto3.client(
        "s3",
        endpoint_url=f"http://{settings.minio_endpoint}",
        aws_access_key_id=settings.minio_root_user,
        aws_secret_access_key=settings.minio_root_password,
        config=Config(signature_version="s3v4"),
        region_name="us-east-1",
    )


def ensure_buckets():
    client = _get_minio()
    for bucket in (BUCKET_SUMMARIES, BUCKET_INVOICES):
        try:
            client.head_bucket(Bucket=bucket)
        except ClientError:
            client.create_bucket(Bucket=bucket)
            policy = (
                f'{{"Version":"2012-10-17","Statement":[{{"Effect":"Allow",'
                f'"Principal":"*","Action":"s3:GetObject",'
                f'"Resource":"arn:aws:s3:::{bucket}/*"}}]}}'
            )
            client.put_bucket_policy(Bucket=bucket, Policy=policy)
            logger.info("Created bucket: %s", bucket)


def _upload(bucket: str, key: str, data: bytes) -> str:
    client = _get_minio()
    client.put_object(Bucket=bucket, Key=key, Body=data, ContentType="application/pdf")
    url = f"{settings.tunnel_base_url}/media/{bucket}/{key}"
    logger.info("Uploaded %s → %s", key, url)
    return url


# ── Colour helpers ────────────────────────────────────────────

def _hex(h: str):
    h = h.lstrip("#")
    return int(h[0:2], 16), int(h[2:4], 16), int(h[4:6], 16)


# ── Discharge Summary PDF ─────────────────────────────────────

def generate_discharge_summary(discharge: dict, simplified_text: str) -> str:
    pdf = FPDF()
    pdf.set_auto_page_break(auto=True, margin=15)
    pdf.add_page()
    pdf.set_margins(15, 15, 15)

    W = pdf.w - 30  # usable width

    # ── Header ────────────────────────────────────────────────
    r, g, b = _hex("#1a5276")
    pdf.set_fill_color(r, g, b)
    pdf.rect(15, 10, W, 22, style="F")
    pdf.set_text_color(255, 255, 255)
    pdf.set_xy(18, 13)
    pdf.set_font("Helvetica", "B", 14)
    pdf.cell(0, 7, settings.hospital_name, ln=False)
    pdf.set_xy(18, 20)
    pdf.set_font("Helvetica", "", 8)
    pdf.cell(0, 5, "Discharge Summary", ln=False)

    # Patient meta — right side
    pdf.set_font("Helvetica", "", 8)
    pdf.set_xy(pdf.w - 90, 13)
    pdf.cell(75, 4, f"Patient: {discharge.get('patient_name','')}", align="R", ln=True)
    pdf.set_xy(pdf.w - 90, 17)
    pdf.cell(75, 4, f"Date: {discharge.get('discharge_date','')}", align="R", ln=True)
    pdf.set_xy(pdf.w - 90, 21)
    pdf.cell(75, 4, f"Doctor: Dr. {discharge.get('doctor_name','')}", align="R", ln=True)

    pdf.set_text_color(0, 0, 0)
    pdf.ln(20)

    def section(title: str, body: str):
        # Blue left bar
        r2, g2, b2 = _hex("#2980b9")
        pdf.set_fill_color(r2, g2, b2)
        pdf.rect(15, pdf.get_y(), 3, 6, style="F")
        # Title
        r3, g3, b3 = _hex("#1a5276")
        pdf.set_text_color(r3, g3, b3)
        pdf.set_font("Helvetica", "B", 9)
        pdf.set_x(20)
        pdf.cell(0, 6, title.upper(), ln=True)
        # Body
        pdf.set_text_color(30, 30, 30)
        pdf.set_font("Helvetica", "", 10)
        pdf.set_x(15)
        pdf.multi_cell(W, 5, body)
        pdf.ln(3)

    # About your stay
    section("About Your Stay", simplified_text or "Please follow your doctor's instructions.")

    # Diagnosis
    section("Diagnosis", discharge.get("primary_diagnosis", ""))

    # Medications
    meds = discharge.get("medications", [])
    if meds:
        r2, g2, b2 = _hex("#2980b9")
        pdf.set_fill_color(r2, g2, b2)
        pdf.rect(15, pdf.get_y(), 3, 6, style="F")
        r3, g3, b3 = _hex("#1a5276")
        pdf.set_text_color(r3, g3, b3)
        pdf.set_font("Helvetica", "B", 9)
        pdf.set_x(20)
        pdf.cell(0, 6, "YOUR MEDICINES", ln=True)
        pdf.ln(2)

        # Table header
        pdf.set_fill_color(*_hex("#1a5276"))
        pdf.set_text_color(255, 255, 255)
        pdf.set_font("Helvetica", "B", 8)
        col_w = [60, 30, 45, 25, 20]
        headers = ["Medicine", "Dose", "When to Take", "Days", "Notes"]
        for i, h in enumerate(headers):
            pdf.cell(col_w[i], 6, h, border=0, fill=True)
        pdf.ln()

        # Table rows
        pdf.set_text_color(30, 30, 30)
        pdf.set_font("Helvetica", "", 8)
        fill = False
        for med in meds:
            if fill:
                pdf.set_fill_color(*_hex("#eef5ff"))
            else:
                pdf.set_fill_color(255, 255, 255)
            row = [
                str(med.get("drug_name", ""))[:28],
                str(med.get("dose", ""))[:14],
                str(med.get("frequency", ""))[:22],
                str(med.get("duration_days", "")) + "d" if med.get("duration_days") else "As dir.",
                str(med.get("instructions", ""))[:10],
            ]
            for i, val in enumerate(row):
                pdf.cell(col_w[i], 5, val, border="B", fill=True)
            pdf.ln()
            fill = not fill
        pdf.ln(4)

    # Home instructions
    instr_parts = []
    if discharge.get("activity_restrictions"):
        instr_parts.append(f"Activity: {discharge['activity_restrictions']}")
    if discharge.get("dietary_instructions"):
        instr_parts.append(f"Diet: {discharge['dietary_instructions']}")
    if instr_parts:
        section("Home Instructions", "\n".join(instr_parts))

    # Warning signs
    if discharge.get("warning_signs"):
        pdf.set_fill_color(*_hex("#fef9e7"))
        pdf.set_draw_color(*_hex("#f39c12"))
        y0 = pdf.get_y()
        pdf.set_font("Helvetica", "B", 9)
        pdf.set_text_color(*_hex("#d68910"))
        pdf.set_x(15)
        pdf.cell(0, 6, "! RETURN IMMEDIATELY IF YOU NOTICE", ln=True)
        pdf.set_text_color(30, 30, 30)
        pdf.set_font("Helvetica", "", 10)
        pdf.set_x(15)
        pdf.multi_cell(W, 5, discharge["warning_signs"])
        pdf.rect(15, y0 - 1, W, pdf.get_y() - y0 + 3, style="D")
        pdf.ln(4)

    # Next appointment
    if discharge.get("appointment_date"):
        pdf.set_fill_color(*_hex("#eafaf1"))
        y0 = pdf.get_y()
        pdf.set_font("Helvetica", "B", 9)
        pdf.set_text_color(*_hex("#1e8449"))
        pdf.set_x(15)
        pdf.cell(0, 6, "YOUR NEXT APPOINTMENT", ln=True)
        pdf.set_text_color(30, 30, 30)
        pdf.set_font("Helvetica", "", 10)
        pdf.set_x(15)
        appt_text = (
            f"Doctor: Dr. {discharge.get('appointment_doctor','')}  |  "
            f"Dept: {discharge.get('appointment_department','')}  |  "
            f"Date: {discharge.get('appointment_date','')}"
        )
        pdf.multi_cell(W, 5, appt_text)
        pdf.rect(15, y0 - 1, W, pdf.get_y() - y0 + 3, style="D")
        pdf.ln(4)

    # Footer
    pdf.set_y(-15)
    pdf.set_font("Helvetica", "", 7)
    pdf.set_text_color(120, 120, 120)
    pdf.cell(0, 5, f"{settings.hospital_name}  |  Emergency: {settings.hospital_emergency_number}  |  This document is for patient reference only.", align="C")

    key = f"{discharge['discharge_id']}_{discharge['patient_id']}_summary.pdf"
    return _upload(BUCKET_SUMMARIES, key, bytes(pdf.output()))


# ── Invoice PDF ───────────────────────────────────────────────

def generate_invoice(invoice_data: dict) -> str:
    pdf = FPDF()
    pdf.set_auto_page_break(auto=True, margin=15)
    pdf.add_page()
    pdf.set_margins(15, 15, 15)
    W = pdf.w - 30

    # Header
    pdf.set_fill_color(*_hex("#1a5276"))
    pdf.rect(15, 10, W, 22, style="F")
    pdf.set_text_color(255, 255, 255)
    pdf.set_xy(18, 13)
    pdf.set_font("Helvetica", "B", 14)
    pdf.cell(0, 7, settings.hospital_name)
    pdf.set_xy(18, 20)
    pdf.set_font("Helvetica", "", 8)
    pdf.cell(0, 5, "Patient Invoice")
    pdf.set_font("Helvetica", "B", 12)
    pdf.set_xy(pdf.w - 65, 13)
    pdf.cell(50, 6, "INVOICE", align="R")
    pdf.set_font("Helvetica", "", 8)
    pdf.set_xy(pdf.w - 65, 19)
    pdf.cell(50, 4, f"#{invoice_data.get('invoice_number','')}", align="R")
    pdf.set_xy(pdf.w - 65, 23)
    pdf.cell(50, 4, datetime.today().strftime("%d %b %Y"), align="R")

    pdf.set_text_color(0, 0, 0)
    pdf.ln(22)

    # Patient info
    pdf.set_font("Helvetica", "B", 9)
    pdf.set_text_color(*_hex("#1a5276"))
    pdf.cell(0, 6, "PATIENT DETAILS", ln=True)
    pdf.set_text_color(30, 30, 30)
    pdf.set_font("Helvetica", "", 10)
    pdf.cell(0, 5, invoice_data.get("patient_name", ""), ln=True)
    if invoice_data.get("registration_number"):
        pdf.set_font("Helvetica", "", 8)
        pdf.set_text_color(100, 100, 100)
        pdf.cell(0, 4, f"Reg: {invoice_data['registration_number']}", ln=True)
    pdf.ln(4)

    # Items table
    pdf.set_fill_color(*_hex("#2c3e50"))
    pdf.set_text_color(255, 255, 255)
    pdf.set_font("Helvetica", "B", 9)
    col_w = [90, 20, 35, 35]
    for h, w in zip(["Description", "Qty", "Rate (Rs.)", "Amount (Rs.)"], col_w):
        pdf.cell(w, 7, h, fill=True)
    pdf.ln()

    pdf.set_text_color(30, 30, 30)
    pdf.set_font("Helvetica", "", 9)
    fill = False
    for item in invoice_data.get("items", []):
        if fill:
            pdf.set_fill_color(*_hex("#f8f8f8"))
        else:
            pdf.set_fill_color(255, 255, 255)
        row = [
            str(item.get("description", ""))[:44],
            str(item.get("quantity", 1)),
            f"{float(item.get('rate', 0)):.2f}",
            f"{float(item.get('amount', 0)):.2f}",
        ]
        aligns = ["L", "C", "R", "R"]
        for i, (val, w) in enumerate(zip(row, col_w)):
            pdf.cell(w, 6, val, border="B", fill=True, align=aligns[i])
        pdf.ln()
        fill = not fill

    # Totals
    pdf.ln(4)
    def total_row(label, value, bold=False, color="#333333"):
        pdf.set_x(pdf.w - 80)
        pdf.set_font("Helvetica", "B" if bold else "", 9)
        pdf.set_text_color(*_hex(color))
        pdf.cell(45, 6, label, align="L")
        pdf.cell(20, 6, f"Rs. {value:.2f}", align="R", ln=True)

    total_row("Total Amount", float(invoice_data.get("total_amount", 0)))
    total_row("Amount Paid", float(invoice_data.get("paid_amount", 0)), color="#27ae60")
    pdf.set_x(pdf.w - 80)
    pdf.set_draw_color(*_hex("#1a5276"))
    pdf.line(pdf.w - 80, pdf.get_y(), pdf.w - 15, pdf.get_y())
    pdf.ln(1)
    total_row("Balance Due", float(invoice_data.get("balance", 0)), bold=True, color="#c0392b")

    # Footer
    pdf.set_y(-15)
    pdf.set_font("Helvetica", "", 7)
    pdf.set_text_color(120, 120, 120)
    pdf.cell(0, 5, f"{settings.hospital_name}  |  Computer-generated invoice  |  For queries contact billing department.", align="C")

    key = f"{invoice_data['discharge_id']}_invoice.pdf"
    return _upload(BUCKET_INVOICES, key, bytes(pdf.output()))
