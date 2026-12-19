#!/usr/bin/env python3
"""Create a report from fictional messages, without any email account."""
import sys
from dataclasses import replace
from datetime import datetime, timedelta

from config import load_settings
from email_clients import EmailMessage
from main import build_report

# Invented people and addresses (example.edu and example.com are reserved for documentation)
SAMPLES = [
    ("Registrar <registrar@example.edu>", "Notificación: período de inscripción abierto", 1, "outlook",
     "Enrollment for the next term is open until June 15."),
    ("Prof. Rivera <rivera@example.edu>", "Cambio de horario de clase", 2, "outlook",
     "The programming class moves to Tuesday at 2 PM, room 301."),
    ("Admissions <admissions@example.edu>", "ALERTA: documentos faltantes", 3, "outlook",
     "Your file is missing a proof of address."),
    ("Security <security@example.com>", "Security notification: new sign-in", 4, "outlook",
     "We detected a sign-in from a new device."),
    ("Family <family@example.com>", "How are you?", 1, "gmail", "Just checking in. Call me on Sunday."),
    ("Family <family@example.com>", "Remember to bring the books", 5, "gmail", "They are on the kitchen table."),
]


def sample_messages(now=None):
    now = now or datetime.now()
    return [EmailMessage(sender, subject, now - timedelta(days=days), body, source)
            for sender, subject, days, source, body in SAMPLES]


def main():
    print("Demo with fictional messages. No mailbox is opened and nothing is sent.")
    settings = replace(load_settings({}), delivery=None)
    build_report(sample_messages(), settings)
    return 0


if __name__ == "__main__":
    sys.exit(main())
