from __future__ import annotations

import logging
import smtplib
from email.mime.multipart import MIMEMultipart
from email.mime.text import MIMEText

from app.config import get_settings

logger = logging.getLogger("bangla_capital.email")


async def send_email(to: str, subject: str, html_body: str) -> bool:
    settings = get_settings()

    if not settings.smtp_enabled:
        logger.info("SMTP disabled. Would send to=%s subject=%s", to, subject)
        return True

    if not settings.smtp_user or not settings.smtp_password:
        logger.warning("SMTP credentials missing; skipping email to %s", to)
        return False

    try:
        msg = MIMEMultipart("alternative")
        msg["Subject"] = subject
        msg["From"] = f"{settings.smtp_from_name} <{settings.smtp_from_email or settings.smtp_user}>"
        msg["To"] = to
        msg.attach(MIMEText(html_body, "html"))

        if settings.smtp_use_tls:
            server = smtplib.SMTP(settings.smtp_host, settings.smtp_port)
            server.starttls()
        else:
            server = smtplib.SMTP_SSL(settings.smtp_host, settings.smtp_port)

        server.login(settings.smtp_user, settings.smtp_password)
        server.sendmail(msg["From"], [to], msg.as_string())
        server.quit()
        logger.info("Email sent to %s: %s", to, subject)
        return True
    except Exception:
        logger.exception("Failed to send email to %s", to)
        return False


async def send_welcome_email(email: str, name: str) -> bool:
    settings = get_settings()
    html = f"""
    <h2>Welcome to {settings.app_name}, {name}!</h2>
    <p>Thank you for registering. {"Your account is pending approval." if settings.require_admin_approval else "You can now log in."}</p>
    <p>{settings.app_tagline}</p>
    """
    return await send_email(email, f"Welcome to {settings.app_name}", html)


async def send_application_received_email(email: str, name: str, app_type: str) -> bool:
    settings = get_settings()
    html = f"""
    <h2>Application Received</h2>
    <p>Hi {name},</p>
    <p>We've received your {app_type} application. Our team will review it and get back to you.</p>
    <p>— {settings.app_name}</p>
    """
    return await send_email(email, f"Application Received — {settings.app_name}", html)


async def send_status_update_email(email: str, name: str, new_status: str) -> bool:
    settings = get_settings()
    html = f"""
    <h2>Application Update</h2>
    <p>Hi {name},</p>
    <p>Your application status has been updated to: <strong>{new_status}</strong>.</p>
    <p>— {settings.app_name}</p>
    """
    return await send_email(email, f"Application Update — {settings.app_name}", html)
