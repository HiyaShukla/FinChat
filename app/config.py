"""Settings used across the app."""

from pathlib import Path

FAQ_PATH = Path(__file__).resolve().parent.parent / "data" / "faqs.json"

# How many FAQs to retrieve for each question.
TOP_K = 3

# If the best match scores below this, no FAQ is returned.
# Kept low on purpose: it only filters questions with almost nothing in common
# with the FAQs. See "Choosing the threshold" in README.md.
MIN_SCORE = 0.13

# Longest message a user can send, in characters. The page has the same limit
# in app/static/index.html (maxlength).
MAX_MESSAGE_LENGTH = 500
