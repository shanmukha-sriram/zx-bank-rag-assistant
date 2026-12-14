"""Greetings and other small talk are answered directly and never reach retrieval.

Without this, "hi" goes through hybrid search + reranking, scores far below the
abstention threshold, and the user gets "I couldn't find sufficient information".
"""
import re
from difflib import get_close_matches

CAPABILITY_HINT = (
    "I'm the ZX Bank Knowledge Assistant. Ask me about ZX Bank's products and policies, "
    'for example: "What are the eligibility requirements for a house loan?"'
)

# (phrases, reply). Phrases are "compact" (lowercase letters only, no spaces) so that
# "Good Morning!", "good  morning" and "goodmorning" are all the same thing.
_INTENTS: list[tuple[list[str], str]] = [
    (["goodmorning", "gudmorning", "gmorning", "gm", "morning"], "Good morning! " + CAPABILITY_HINT),
    (["goodafternoon", "gudafternoon", "afternoon"], "Good afternoon! " + CAPABILITY_HINT),
    (["goodevening", "gudevening", "evening"], "Good evening! " + CAPABILITY_HINT),
    (["goodnight", "gudnight", "gn"], "Good night! Come back any time you have a question about ZX Bank."),
    (
        ["hi", "hii", "hiii", "hello", "hellow", "helo", "hey", "heyy", "heya", "hy", "yo", "hola",
         "namaste", "hellothere", "hithere", "heythere", "greetings", "sup", "wassup"],
        "Hello! " + CAPABILITY_HINT,
    ),
    (
        ["thanks", "thankyou", "thanku", "thx", "tysm", "ty", "cheers", "thanksalot",
         "thankssomuch", "thankyouverymuch", "thankyousomuch"],
        "You're welcome! Let me know if you have any other questions about ZX Bank.",
    ),
    (
        ["bye", "byebye", "goodbye", "seeyou", "seeya", "cya", "takecare", "ttyl"],
        "Goodbye! Come back any time you have a question about ZX Bank.",
    ),
    (
        ["howareyou", "howareu", "howru", "howdoyoudo", "howsitgoing", "whatsup"],
        "I'm doing well, thank you for asking! " + CAPABILITY_HINT,
    ),
    (
        ["whoareyou", "whatareyou", "whatisyourname", "yourname", "whatcanyoudo", "whatdoyoudo",
         "help", "needhelp", "canyouhelpme", "canyouhelp"],
        CAPABILITY_HINT,
    ),
]

_MAX_WORDS = 6          # longer messages are real questions, never small talk
_MIN_FUZZY_LEN = 6      # shorter phrases must match exactly ("hi" must not fuzzy-match "he")
_FUZZY_CUTOFF = 0.8     # similarity needed to forgive typos like "goodmrng"

_LOOKUP = {phrase: reply for phrases, reply in _INTENTS for phrase in phrases}
_FUZZY_CANDIDATES = [p for p in _LOOKUP if len(p) >= _MIN_FUZZY_LEN]

_LEADING_GREETING = re.compile(
    r"^\s*(?:hi+|hello+|hey+|heya|good\s*(?:morning|afternoon|evening)|gm)\b[\s,!.:;\-]*",
    re.IGNORECASE,
)


def _compact(text: str) -> str:
    letters = re.sub(r"[^a-z]", "", text.lower())
    return re.sub(r"(.)\1{2,}", r"\1", letters)  # "hellooo" -> "hello", "byeee" -> "bye"


def detect_smalltalk(message: str) -> str | None:
    """Return a canned reply if the whole message is small talk, otherwise None."""
    if len(message.split()) > _MAX_WORDS:
        return None

    compact = _compact(message)
    if not compact:
        return None

    if compact in _LOOKUP:
        return _LOOKUP[compact]

    if len(compact) >= _MIN_FUZZY_LEN:
        match = get_close_matches(compact, _FUZZY_CANDIDATES, n=1, cutoff=_FUZZY_CUTOFF)
        if match:
            return _LOOKUP[match[0]]

    return None


def strip_leading_greeting(message: str) -> str:
    """'Hi, what documents does a house loan need?' -> 'what documents does a house loan need?'"""
    stripped = _LEADING_GREETING.sub("", message, count=1).strip()
    return stripped or message
