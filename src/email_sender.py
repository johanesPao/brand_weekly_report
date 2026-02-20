import logging
import smtplib
from email.mime.text import MIMEText
from email.mime.multipart import MIMEMultipart
from email.mime.base import MIMEBase
from email import encoders
from pathlib import Path
from typing import Dict, List, Optional


logger = logging.getLogger(__name__)


def compose_email(
    subject: str,
    body: str,
    from_email: str,
    to_recipients: List[str],
    cc_recipients: Optional[List[str]] = None,
    attachment_path: Optional[str] = None,
) -> MIMEMultipart:
    msg = MIMEMultipart()
    msg["From"] = from_email
    msg["To"] = ", ".join(to_recipients)
    msg["Subject"] = subject

    if cc_recipients:
        msg["Cc"] = ", ".join(cc_recipients)

    msg.attach(MIMEText(body, "plain"))

    if attachment_path:
        attachment_file = Path(attachment_path)
        if attachment_file.exists():
            with open(attachment_file, "rb") as f:
                part = MIMEBase("application", "octet-stream")
                part.set_payload(f.read())
            encoders.encode_base64(part)
            part.add_header(
                "Content-Disposition", f"attachment; filename= {attachment_file.name}"
            )
            msg.attach(part)
            logger.info(f"Attached file: {attachment_file.name}")
        else:
            logger.warning(f"Attachment file not found: {attachment_path}")

    return msg


def send_email(message: MIMEMultipart, config: Dict) -> bool:
    smtp_host = config.get("smtp_host", "smtp.gmail.com")
    smtp_port = config.get("smtp_port", 587)
    username = config.get("username")
    password = config.get("password")

    if not username or not password:
        raise ValueError("SMTP username or password not configured")

    try:
        server = smtplib.SMTP(smtp_host, smtp_port)
        server.starttls()
        server.login(username, password)

        to_recipients = message["To"].split(", ")
        cc_recipients = message.get("Cc")
        if cc_recipients:
            cc_list = cc_recipients.split(", ")
            to_recipients.extend(cc_list)

        server.send_message(message)
        server.quit()

        logger.info(f"Email sent successfully to: {message['To']}")
        return True

    except smtplib.SMTPException as e:
        logger.error(f"SMTP error occurred: {e}")
        raise
    except Exception as e:
        logger.error(f"Failed to send email: {e}")
        raise
