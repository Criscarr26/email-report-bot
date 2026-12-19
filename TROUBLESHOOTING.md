# Troubleshooting

| Message | Cause | What to do |
|---|---|---|
| `credentials not set, skipped` | The email or the password of that mailbox is empty | Fill in both in `.env`, next to `main.py` |
| `the server rejected the login; use an app password` | Normal password, expired app password, or an Outlook account that only accepts OAuth | Create an app password. For Outlook see the note in [INSTALLATION.md](INSTALLATION.md#outlook) |
| `cannot reach <host>:<port>` | No network, a firewall that blocks port 993, or a wrong host | Check the connection and the `*_IMAP_HOST` and `*_IMAP_PORT` settings |
| `PERSONAL_SENDER not set, skipped` | Gmail is only read for one sender | Set `PERSONAL_SENDER` (the old name `MOM_EMAIL` also works) |
| `is not a valid sender address` | `PERSONAL_SENDER` has spaces, quotes or no `@` | Write only the address, for example `person@example.com` |
| `Configuration error: ...` | A number or a true/false setting has another value | The message names the setting to correct |
| `No messages found` | The mailbox is empty or the sender has not written | Check `PERSONAL_SENDER` |
| `could not send the report through ...` | The SMTP server refused the message | The report is still in `reports/`. Check the `SMTP_*` settings |
| `Permission denied` when saving | The report of the same second is open in Excel | Close it and run again |

To separate a mailbox problem from a report problem, run `python demo.py`: it uses no account.
