#!/usr/bin/env python3
"""Email report bot: read two mailboxes and write an Excel report."""
import sys

from categorizer import categorize
from config import ConfigError, load_settings
from email_clients import ImapClient, MailboxError
from mailer import DeliveryError, send_report
from report_generator import ReportGenerator


def read_mailbox(account, limit, sender=None):
    """Return (messages, worked). A mailbox that fails does not stop the other one."""
    name = account.source.capitalize()
    if not account.ready:
        print(f"{name}: credentials not set, skipped")
        return [], False
    try:
        with ImapClient(account) as box:
            messages = box.fetch(sender=sender, limit=limit)
    except (MailboxError, OSError) as error:
        print(f"{name}: {error}")
        return [], False
    print(f"{name}: {len(messages)} messages read")
    return messages, True


def build_report(messages, settings):
    """Categorize, write the workbook and send it if delivery is configured."""
    groups = categorize(messages, settings.include_notifications)
    totals = {category: len(items) for category, items in groups.items()}
    for category, count in totals.items():
        print(f"  {category}: {count}")
    path = ReportGenerator(settings.output_dir).generate_report(groups)
    print(f"Report saved to {path}")
    if settings.delivery:
        send_report(path, settings.delivery, totals)
        print(f"Report sent to {settings.delivery.to}")
    return path


def main(settings=None):
    try:
        settings = settings or load_settings()
    except ConfigError as error:
        print(f"Configuration error: {error}")
        return 2
    messages, outlook_ok = read_mailbox(settings.outlook, settings.limit)
    gmail_ok = False
    if settings.personal_sender:
        personal, gmail_ok = read_mailbox(settings.gmail, settings.limit, settings.personal_sender)
        messages += personal
    else:
        print("Gmail: PERSONAL_SENDER not set, skipped")
    if not (outlook_ok or gmail_ok):
        print("No mailbox could be read. See TROUBLESHOOTING.md or try: python demo.py")
        return 1
    if not messages:
        print("No messages found, so no report was created")
        return 0
    try:
        build_report(messages, settings)
    except DeliveryError as error:
        print(error)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
