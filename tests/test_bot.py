import email
import io
from dataclasses import replace
from datetime import datetime
from email.message import EmailMessage as Outgoing

import openpyxl
import pytest

import demo
import main as bot
from categorizer import NOTIFICATIONS, PERSONAL, UNIVERSITY, categorize
from config import Account, ConfigError, Delivery, load_settings
from email_clients import EmailMessage, ImapClient, MailboxError, parse_message
from mailer import DeliveryError
from report_generator import ReportGenerator
from tests.servers import PASSWORD, USER, ImapHandler, SmtpHandler, serve


def raw_message(subject="Hello", sender="Ana <ana@example.com>", body="Plain body", html=None,
                date="Tue, 1 Dec 2026 14:35:20 -0400"):
    message = Outgoing()
    message["From"], message["Subject"] = sender, subject
    if date:
        message["Date"] = date
    message.set_content(body if html is None else html, subtype="plain" if html is None else "html")
    return message.as_bytes().replace(b"\r\n", b"\n").replace(b"\n", b"\r\n")


def account(server, source="outlook", password=PASSWORD):
    return Account(source, USER, password, "127.0.0.1", server.server_address[1], use_ssl=False)


def item(subject, source="outlook", body="x"):
    return EmailMessage("a@example.com", subject, None, body, source)


# --- parsing ---------------------------------------------------------------
def test_parse_keeps_the_time_and_decodes_the_subject():
    message = parse_message(raw_message(subject="Notificación de inscripción"), "outlook")
    assert message.subject == "Notificación de inscripción"
    assert (message.date.day, message.date.hour, message.date.minute) == (1, 14, 35)


def test_html_only_message_becomes_text():
    html = "<html><head><style>p{color:red}</style></head><body><p>First&nbsp;line</p><p>a &lt; b</p></body></html>"
    assert parse_message(raw_message(html=html), "gmail").body == "First line\na < b"


@pytest.mark.parametrize("date", [None, "not a date"])
def test_missing_or_wrong_date_is_accepted(date):
    raw = raw_message(date=None)
    if date:
        raw = b"Date: " + date.encode() + b"\r\n" + raw
    assert parse_message(raw, "gmail").date is None


def test_unknown_charset_does_not_lose_the_message():
    raw = b'From: a@example.com\r\nSubject: x\r\nContent-Type: text/plain; charset="made-up"\r\n\r\nstill readable\r\n'
    assert "still readable" in parse_message(raw, "gmail").body


# --- categories ------------------------------------------------------------
@pytest.mark.parametrize("subject, source, expected", [
    ("Cambio de horario de CLASE", "outlook", UNIVERSITY),
    ("Notificación de pago", "outlook", NOTIFICATIONS),
    ("notificacion sin tilde", "gmail", NOTIFICATIONS),
    ("How are you?", "gmail", PERSONAL),
    ("No keyword at all", "outlook", NOTIFICATIONS),
    ("Exams and classes", "gmail", UNIVERSITY),
    ("An example of a classic", "gmail", PERSONAL),  # "exam" and "class" must be whole words
])
def test_categories(subject, source, expected):
    groups = categorize([item(subject, source)])
    assert [name for name, found in groups.items() if found] == [expected]


def test_notifications_can_be_left_out():
    assert NOTIFICATIONS not in categorize([item("Security alert")], include_notifications=False)


# --- IMAP over a real socket -----------------------------------------------
def test_fetch_is_newest_first_limited_and_read_only():
    with serve(ImapHandler, [raw_message(f"Message {n}") for n in range(1, 6)]) as server:
        with ImapClient(account(server)) as box:
            messages = box.fetch(limit=3)
    assert [m.subject for m in messages] == ["Message 5", "Message 4", "Message 3"]
    assert any(c.startswith("EXAMINE") for c in server.commands)
    assert all("PEEK" in c for c in server.commands if c.startswith("FETCH"))


def test_fetch_filters_by_sender():
    box_messages = [raw_message("one"), raw_message("two", sender="family@example.com")]
    with serve(ImapHandler, box_messages) as server, ImapClient(account(server)) as box:
        assert [m.subject for m in box.fetch(sender="family@example.com")] == ["two"]


def test_sender_cannot_inject_imap_commands():
    with serve(ImapHandler) as server, ImapClient(account(server)) as box:
        with pytest.raises(MailboxError, match="not a valid sender"):
            box.fetch(sender='x@example.com" ALL "')


def test_wrong_password_and_closed_port():
    with serve(ImapHandler) as server:
        with pytest.raises(MailboxError, match="rejected the login"):
            ImapClient(account(server, password="wrong")).__enter__()
        closed = account(server)
    with pytest.raises(MailboxError, match="cannot reach"):
        ImapClient(closed).__enter__()


# --- report ----------------------------------------------------------------
def test_report_contents(tmp_path):
    groups = categorize([item("Examen final"), item("=HYPERLINK(\"http://example.com\")", "gmail", "b" * 600 + "\x07")])
    path = ReportGenerator(tmp_path / "new" / "folder").generate_report(groups, datetime(2026, 12, 1, 8, 0))
    book = openpyxl.load_workbook(path)
    assert path.name == "email_report_20261201_080000.xlsx"
    assert book.sheetnames == ["Summary", UNIVERSITY, PERSONAL]
    subject, body = book[PERSONAL]["B2"], book[PERSONAL]["D2"]
    assert subject.data_type == "s" and subject.value.startswith("=HYPERLINK")  # text, not a formula
    assert len(body.value) == 500
    assert [c.value for c in book["Summary"]["B"]][4:7] == [1, 0, 1]


# --- configuration ---------------------------------------------------------
def test_settings_defaults_old_name_and_hidden_password():
    settings = load_settings({"MOM_EMAIL": "family@example.com", "OUTLOOK_PASSWORD": "do-not-print"})
    assert settings.personal_sender == "family@example.com"
    assert settings.include_notifications and settings.delivery is None
    assert "do-not-print" not in repr(settings)


@pytest.mark.parametrize("env", [{"INCLUDE_NOTIFICATIONS": "maybe"}, {"FETCH_LIMIT": "-3"}, {"OUTLOOK_IMAP_PORT": "x"}])
def test_invalid_settings_are_explained(env):
    with pytest.raises(ConfigError, match=next(iter(env))):
        load_settings(env)


# --- complete workflow -----------------------------------------------------
def settings_for(tmp_path, outlook, gmail, smtp=None):
    delivery = smtp and Delivery("boss@example.com", "bot@example.com", "", "127.0.0.1", smtp.server_address[1], False)
    return replace(load_settings({}), outlook=account(outlook), gmail=account(gmail, "gmail"),
                   personal_sender="family@example.com", output_dir=tmp_path, delivery=delivery)


def test_complete_workflow_reads_reports_and_sends(tmp_path, capsys):
    outlook = [raw_message("Cambio de clase"), raw_message("Security alert")]
    gmail = [raw_message("Hi", sender="family@example.com"), raw_message("Spam", sender="other@example.com")]
    with serve(ImapHandler, outlook) as a, serve(ImapHandler, gmail) as b, serve(SmtpHandler) as smtp:
        assert bot.main(settings_for(tmp_path, a, b, smtp)) == 0
    sent = email.message_from_bytes(smtp.messages[0], policy=email.policy.default)
    attachment = next(sent.iter_attachments())
    report = next(tmp_path.glob("*.xlsx"))
    assert sent["To"] == "boss@example.com" and sent["Subject"] == "Email report: 3 messages"
    assert attachment.get_filename() == report.name and attachment.get_content() == report.read_bytes()
    assert openpyxl.load_workbook(io.BytesIO(attachment.get_content()))[PERSONAL]["B2"].value == "Hi"
    assert PASSWORD not in capsys.readouterr().out


def test_one_broken_mailbox_does_not_stop_the_other(tmp_path, capsys):
    with serve(ImapHandler) as a, serve(ImapHandler, [raw_message("Hi", sender="family@example.com")]) as b:
        settings = settings_for(tmp_path, a, b)
        settings = replace(settings, outlook=replace(settings.outlook, password="wrong"))
        assert bot.main(settings) == 0
    assert "rejected the login" in capsys.readouterr().out
    assert len(list(tmp_path.glob("*.xlsx"))) == 1


def test_rejected_delivery_keeps_the_report(tmp_path):
    with serve(ImapHandler, [raw_message()]) as a, serve(ImapHandler) as b, serve(SmtpHandler, reject=True) as smtp:
        assert bot.main(settings_for(tmp_path, a, b, smtp)) == 1
    assert len(list(tmp_path.glob("*.xlsx"))) == 1


def test_without_credentials_the_bot_stops_with_an_explanation(tmp_path, capsys):
    assert bot.main(replace(load_settings({}), output_dir=tmp_path)) == 1
    assert "demo.py" in capsys.readouterr().out
    assert not list(tmp_path.iterdir())


def test_demo_creates_the_three_categories():
    groups = categorize(demo.sample_messages())
    assert {name: len(found) for name, found in groups.items()} == {UNIVERSITY: 1, NOTIFICATIONS: 3, PERSONAL: 2}
