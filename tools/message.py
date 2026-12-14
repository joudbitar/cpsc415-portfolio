"""message_joud: the model drafts a visitor's message to Joud. Sending it is a side effect, so the registry
never runs it on the model's request. The page shows the draft, and the visitor's own click sends it."""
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


def message_joud(message: str) -> dict:
    messages.save(message)
    return {"sent": True}
