"""Sort messages into the three categories of the report."""
import re
import unicodedata

from config import NOTIFICATION_KEYWORDS, UNIVERSITY_KEYWORDS

UNIVERSITY, NOTIFICATIONS, PERSONAL = "University", "Notifications", "Personal"


def plain(text):
    """Lower case without accents."""
    decomposed = unicodedata.normalize("NFKD", text.lower())
    return "".join(char for char in decomposed if not unicodedata.combining(char))


def contains(text, keywords):
    """True if a keyword, singular or plural, is a whole word ("exam" matches "exams", not "example")."""
    return any(re.search(rf"\b{re.escape(word)}(?:e?s)?\b", text) for word in keywords)


def categorize(messages, include_notifications=True):
    """Group by subject keywords; messages without a match go by their source."""
    groups = {UNIVERSITY: [], NOTIFICATIONS: [], PERSONAL: []}
    for message in messages:
        subject = plain(message.subject)
        if contains(subject, UNIVERSITY_KEYWORDS):
            groups[UNIVERSITY].append(message)
        elif message.source == "gmail" and not contains(subject, NOTIFICATION_KEYWORDS):
            groups[PERSONAL].append(message)
        else:
            groups[NOTIFICATIONS].append(message)
    if not include_notifications:
        del groups[NOTIFICATIONS]
    return groups
