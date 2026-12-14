"""message_joud: the model drafts a visitor's message to Joud. Sending it is a side effect, so the registry
never runs it on the model's request. The page shows the draft, and the visitor's own click sends it."""
import re

import messages

SCHEMA = {"type": "function", "function": {
    "name": "message_joud",
    "description": "Draft a message to Joud for the visitor. Call this only when the visitor asks you to tell Joud "
                   "something or to get in touch with him, and has said what to tell him. The page shows them the "
                   "draft with a Send button, and nothing is sent until they press it.",
    "parameters": {"type": "object",
                   "properties": {"message": {"type": "string", "minLength": 1, "maxLength": messages.MAX_TEXT,
                                              "description": "What to tell Joud, copied in the visitor's own words "
                                                             "and the language they wrote in, never translated, with "
                                                             "their name and contact details if they gave any"}},
                   "required": ["message"]}}}


# "tell joud i said hi": the visitor has said what they want, so no model decides whether it is a message.
# Only at the start, so the same words inside a pasted job description do not count.
ASKS = re.compile(r"""^(?:(?:hey|hi|ok|okay|please|pls|plz|can|could|would|will|you|u|just)[\s,]+)*
                      (?:(?:tell|message|text|let)\s+joud\b(?!['\u2019]s)(?:\s+know)?|send\s+joud\s+(?:a\s+)?(?:message|note|msg))
                      [\s,:]*(?:(?:that|saying)\b[\s,:]*)?(?P<text>.*)$""", re.IGNORECASE | re.DOTALL | re.VERBOSE)
ASKS_ARABIC = re.compile(r"^(?:قل|قول|قولي|أخبر|اخبر|خبر|أخبري|اخبري|خبري)\s+ل?جود[\s،:]*(?P<text>.*)$", re.DOTALL)


def asked(question: str) -> str | None:
    """The message in "Tell Joud <message>", in the visitor's own words. None if there is none."""
    found = ASKS.match(question.strip()) or ASKS_ARABIC.match(question.strip())
    text = found["text"].strip() if found else ""
    return text if re.search(r"\w", text) and text.lower().rstrip("?!. ") not in {"for me", "something", "a message"} else None


def message_joud(message: str) -> dict:
    messages.save(message)
    return {"sent": True}
