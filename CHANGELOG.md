# Changelog

## 2.0.0 - 2026-12-19

### Added
- Optional delivery of the report by SMTP.
- 27 tests with local IMAP and SMTP servers, and continuous integration.
- Settings for other IMAP servers, for the number of messages and for the personal sender.

### Fixed
- `requirements.txt` asked for an openpyxl version that was never published, so the installation failed.
- The time of every message was lost and some dates were not read.
- Messages that only have HTML appeared as "(No Body)".
- `INCLUDE_NOTIFICATIONS` was documented but had no effect.
- Text that starts with `=` could run as a formula in Excel.
- Reading a message could mark it as read. The mailbox is now opened read-only.

### Changed
- The report is in English. The category rules moved to `categorizer.py`.
- The guides described OAuth and Exchange code that was not in the project. They now match the code.

## 1.0.0

- First version: Outlook and Gmail over IMAP, three categories, Excel report and demo.
