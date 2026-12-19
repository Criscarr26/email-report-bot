"""Read messages over IMAP with the Python standard library."""
import email
import email.policy
import html
import imaplib
import re
from dataclasses import dataclass
from datetime import datetime
from email.utils import parsedate_to_datetime

TIMEOUT_SECONDS = 30


class MailboxError(RuntimeError):
    """The mailbox could not be opened or read."""


@dataclass
class EmailMessage:
    """One message in the format shared by every source."""
    sender: str
    subject: str
    date: "datetime | None"
    body: str
    source: str


def html_to_text(markup):
    """Small HTML to text conversion for messages without a plain text part."""
    markup = re.sub(r"(?is)<(script|style|head).*?</\1>", " ", markup)
    markup = re.sub(r"(?i)<br\s*/?>|</(p|div|tr|li|h\d)>", "\n", markup)
    text = html.unescape(re.sub(r"(?s)<[^>]+>", " ", markup))
    lines = (re.sub(r"[ \t\xa0]+", " ", line).strip() for line in text.splitlines())
    return "\n".join(line for line in lines if line)


def parse_message(raw, source):
    """Turn the raw bytes of a message into an EmailMessage."""
    msg = email.message_from_bytes(raw, policy=email.policy.default)
    try:
        date = parsedate_to_datetime(str(msg["Date"]))
    except (TypeError, ValueError):
        date = None
    body = ""
    part = msg.get_body(preferencelist=("plain", "html"))
    if part is not None:
        try:
            body = part.get_content()
        except (LookupError, UnicodeError):  # unknown or wrong charset
            body = (part.get_payload(decode=True) or b"").decode("utf-8", errors="replace")
        if part.get_content_type() == "text/html":
            body = html_to_text(body)
    return EmailMessage(
        sender=str(msg["From"] or "Unknown"),
        subject=str(msg["Subject"] or "(No subject)"),
        date=date,
        body=body.strip() or "(No body)",
        source=source,
    )


class ImapClient:
    """Read-only access to one mailbox: `with ImapClient(account) as box: box.fetch()`."""

    def __init__(self, account):
        self.account = account
        self.imap = None

    def __enter__(self):
        factory = imaplib.IMAP4_SSL if self.account.use_ssl else imaplib.IMAP4
        try:
            self.imap = factory(self.account.host, self.account.port, timeout=TIMEOUT_SECONDS)
        except OSError as error:
            raise MailboxError(f"cannot reach {self.account.host}:{self.account.port} ({error})") from error
        try:
            self.imap.login(self.account.email, self.account.password)
        except imaplib.IMAP4.error as error:
            self.close()
            raise MailboxError("the server rejected the login; use an app password") from error
        return self

    def __exit__(self, *exc_info):
        self.close()

    def close(self):
        if self.imap is not None:
            try:
                self.imap.logout()
            except (imaplib.IMAP4.error, OSError):
                pass
            self.imap = None

    def fetch(self, sender=None, limit=50):
        """Return up to `limit` of the newest messages, newest first."""
        if sender and not re.fullmatch(r"[^\s\"\\@]+@[^\s\"\\@]+", sender):
            raise MailboxError(f"{sender!r} is not a valid sender address")
        # readonly and BODY.PEEK: the bot never marks a message as read
        status, _ = self.imap.select("INBOX", readonly=True)
        if status != "OK":
            raise MailboxError("cannot open INBOX")
        criteria = ("FROM", f'"{sender}"') if sender else ("ALL",)
        status, found = self.imap.search(None, *criteria)
        if status != "OK":
            raise MailboxError("the search failed")
        messages = []
        for number in reversed((found[0] or b"").split()[-limit:]):
            status, data = self.imap.fetch(number, "(BODY.PEEK[])")
            raw = next((item[1] for item in data or [] if isinstance(item, tuple)), None)
            if status == "OK" and raw:
                messages.append(parse_message(raw, self.account.source))
        return messages
