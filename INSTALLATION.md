# Installation

## 1. Requirements

- Python 3.9 or newer
- For real mailboxes: an account that allows IMAP with an app password. The demo and the tests need no account.

## 2. Get the code and the dependencies

```bash
git clone https://github.com/Criscarr26/email-report-bot.git
cd email-report-bot
python -m venv .venv
# Windows: .venv\Scripts\activate      macOS and Linux: source .venv/bin/activate
pip install -r requirements.txt
```

## 3. Check that it works, without any account

```bash
python demo.py
```

It writes a report with fictional messages to `reports/`.

## 4. Connect real mailboxes

Copy `.env.example` to `.env` and fill it in.

### Gmail

1. Turn on two-step verification in your Google account.
2. Create an app password at <https://myaccount.google.com/apppasswords>.
3. Set `GMAIL_EMAIL`, `GMAIL_APP_PASSWORD` and `PERSONAL_SENDER` (the only sender that is read).

The bot uses IMAP, so no Google Cloud project, OAuth client or `credentials.json` is needed.

### Outlook

Set `OUTLOOK_EMAIL` and `OUTLOOK_PASSWORD`. Microsoft has been retiring password login over IMAP: many personal
and Microsoft 365 accounts now accept only OAuth, which this project does not implement. If the server rejects
the login with a correct app password, that is the usual reason. `OUTLOOK_IMAP_HOST` lets you point the first
mailbox to any other IMAP server.

## 5. Run

```bash
python main.py
```

| Exit code | Meaning |
|---|---|
| 0 | The report was created, or the mailboxes had no messages |
| 1 | No mailbox could be read, or the report could not be sent |
| 2 | A setting has an invalid value |

## 6. Send the report by email (optional)

Set `REPORT_TO`. `SMTP_USER` and `SMTP_PASSWORD` default to the Gmail account. If the delivery fails, the report
stays on disk.
