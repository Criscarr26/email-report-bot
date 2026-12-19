# Email Bot - Report Generator

A Python automation bot that reads emails from Outlook (university notifications) and Gmail (personal emails), sorts them into categories and generates an Excel report. It can also send the finished report by email.

![Summary sheet of the demo report](docs/summary.png)

![University, notification and personal messages of the demo report](docs/notifications.png)

Both images come from `python demo.py`, which uses **fictional messages**.

## Features

- Connect to Outlook for university emails and notifications
- Connect to Gmail for personal emails (from a specific sender)
- Automatic email categorization (University, Notifications, Personal), with keywords in Spanish and English
- Generate formatted Excel (XLSX) reports with email data
- Summary statistics sheet
- Optional delivery of the report by SMTP
- Easy configuration via `.env` file
- Scheduled automation support
- Read-only: it never deletes, moves or marks a message as read
- If one mailbox fails, the report is still created with the other

## Requirements

- Python 3.9+
- For real use: one or two mailboxes that allow IMAP with an app password
- For the demo and the tests: no account at all

## Installation

### 1. Clone/Download the Project

```bash
git clone https://github.com/Criscarr26/email-report-bot.git
cd email-report-bot
```

### 2. Install Dependencies

```bash
pip install -r requirements.txt
```

### 3. Try it without an account

```bash
python demo.py
```

### 4. Set Up Configuration

```bash
cp .env.example .env
```

Fill in `.env`. The main settings are:

| Setting | Meaning | Default |
|---|---|---|
| `OUTLOOK_EMAIL`, `OUTLOOK_PASSWORD` | First mailbox and its app password | empty: skipped |
| `GMAIL_EMAIL`, `GMAIL_APP_PASSWORD` | Second mailbox and its app password | empty: skipped |
| `PERSONAL_SENDER` | The only sender read from Gmail (`MOM_EMAIL` still works) | empty: Gmail skipped |
| `INCLUDE_NOTIFICATIONS` | Include that category in the report | `true` |
| `FETCH_LIMIT` | Newest messages to read from each mailbox | `50` |
| `REPORT_OUTPUT_DIR` | Output folder | `./reports` |
| `REPORT_TO` | Send the report to this address (with the `SMTP_*` settings) | empty: not sent |

Both mailboxes use IMAP with an **app password**; Gmail does not need a Google Cloud project. Many Outlook
accounts now accept only OAuth, which this project does not implement. The steps for each provider are in
[INSTALLATION.md](INSTALLATION.md).

## Usage

### Run the Bot

```bash
python main.py
```

The bot will:
1. Connect to Outlook
2. Fetch your latest emails
3. Connect to Gmail (if configured)
4. Fetch emails from specified sender
5. Categorize all emails
6. Generate an Excel report in `./reports/`
7. Send it by email, only if `REPORT_TO` is set

### Output

Reports are saved as `email_report_YYYYMMDD_HHMMSS.xlsx` with:
- **Summary Sheet**: Total counts by category
- **University Sheet**: University-related emails
- **Notifications Sheet**: Notification emails, and Outlook messages without a known keyword
- **Personal Sheet**: Emails from the personal sender you configure

## How it works

```mermaid
flowchart LR
    O[Outlook<br/>IMAP] --> P[email_clients.py<br/>decode headers, dates, text or HTML]
    G[Gmail<br/>IMAP, one sender] --> P
    P --> C[categorizer.py<br/>keywords without accents]
    C --> R[report_generator.py<br/>Excel workbook]
    R --> D[(reports/)]
    R -. optional .-> M[mailer.py<br/>SMTP]
```

- **Categories.** The subject is compared, without case or accents, with whole words: "exam" matches "Exams" but
  not "example". University keywords win over notification keywords.
- **Excel safety.** Message text is always stored as text, so a subject that starts with `=` cannot run as a formula.

## Tests

```bash
pip install -r requirements-dev.txt
python -m pytest -q
```

27 tests. They start small IMAP and SMTP servers on `127.0.0.1` and run the complete workflow through real
sockets: login, read-only search, sender filter, wrong password, unreachable server, report contents, delivery
with the workbook attached, and a delivery that the server rejects. **They do not prove access to a real Outlook
or Gmail account**, which depends on the provider and on your credentials.

## Scheduling (Optional)

### Windows Task Scheduler

1. Create a batch file `run_bot.bat`:
```batch
@echo off
cd C:\path\to\email-report-bot
python main.py
pause
```

2. Open Task Scheduler
3. Create Basic Task
4. Set trigger (e.g., daily at 9 AM)
5. Set action: Start program → `run_bot.bat`

### Linux/Mac (Cron)

Add to crontab:
```bash
0 9 * * * cd /path/to/bot && python main.py
```

## Project Structure

```
email-report-bot/
├── main.py                 # Complete workflow
├── demo.py                 # Same workflow with fictional messages
├── config.py               # Settings from the environment or .env
├── email_clients.py        # IMAP client and message parsing
├── categorizer.py          # Category rules
├── report_generator.py     # Excel report
├── mailer.py               # Optional SMTP delivery
├── tests/                  # Tests and the local IMAP and SMTP servers
├── .env.example            # Configuration template
├── INSTALLATION.md         # Provider setup, step by step
├── TROUBLESHOOTING.md      # Messages, causes and solutions
├── SECURITY.md             # What is protected and what you must protect
└── reports/                # Output folder (created automatically, not in Git)
```

## Limitations

- Password login only (no OAuth), so some Outlook accounts cannot be used.
- Categories depend on subject keywords; a message without keywords goes by its mailbox.
- Attachments are not read.

## Future Enhancements

- [ ] OAuth login for Outlook and Gmail
- [ ] Advanced email filtering (regex, date ranges)
- [ ] Email attachment extraction
- [ ] PDF and Word report formats
- [ ] Email analytics and charts

## License

MIT, see [LICENSE](LICENSE).
