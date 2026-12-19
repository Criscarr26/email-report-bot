"""Send the finished report as an attachment (optional)."""
import smtplib
import ssl
from email.message import EmailMessage as OutgoingMessage

from email_clients import TIMEOUT_SECONDS

XLSX = ("application", "vnd.openxmlformats-officedocument.spreadsheetml.sheet")


class DeliveryError(RuntimeError):
    """The report was created but could not be sent."""


def build_message(report_path, delivery, totals):
    message = OutgoingMessage()
    message["Subject"] = f"Email report: {sum(totals.values())} messages"
    message["From"] = delivery.user or delivery.to
    message["To"] = delivery.to
    message.set_content("\n".join(f"{name}: {count}" for name, count in totals.items()))
    message.add_attachment(report_path.read_bytes(), maintype=XLSX[0], subtype=XLSX[1], filename=report_path.name)
    return message


def send_report(report_path, delivery, totals):
    message = build_message(report_path, delivery, totals)
    try:
        with smtplib.SMTP(delivery.host, delivery.port, timeout=TIMEOUT_SECONDS) as server:
            if delivery.use_tls:
                server.starttls(context=ssl.create_default_context())
            if delivery.password:
                server.login(delivery.user, delivery.password)
            server.send_message(message)
    except (smtplib.SMTPException, OSError) as error:
        raise DeliveryError(f"could not send the report through {delivery.host}:{delivery.port} ({error})") from error
