# Security

## What the bot protects

- **Credentials** are read only from the environment or `.env`, which Git ignores. Passwords are left out of the
  `repr` of the settings, so they do not reach logs or tracebacks.
- **Connections** use TLS by default, with certificate checking (IMAP on port 993, SMTP with STARTTLS).
- **The mailbox is opened read-only** and messages are fetched with `BODY.PEEK`: nothing is deleted, moved or
  marked as read.
- **Message text is stored as text in Excel.** A subject such as `=HYPERLINK(...)` cannot run as a formula.
- **The sender filter is validated** before it is used in an IMAP search.

## What you have to protect

- The reports contain the sender, the subject and up to 500 characters of each message. They are ignored by Git;
  keep them private and delete them when they are no longer needed.
- Use app passwords, not your main password, and revoke them when you stop using the bot.
- `*_IMAP_SSL=false` and `SMTP_TLS=false` exist for local test servers. Do not use them on a real network.

## Reporting a vulnerability

Use [private vulnerability reporting](https://github.com/Criscarr26/email-report-bot/security) on GitHub, or open an
issue without including credentials or message contents.
