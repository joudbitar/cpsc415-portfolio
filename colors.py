"""Minecraft color codes in an answer: a section sign and one character, such as §6 for gold. §r ends a color.

The model writes them, the widget draws them, and everything that reads an answer as text uses plain().
"""
import re

DOUBLED = re.compile(r"§[0-9a-f](?=[a-d][A-Z])")       # "§bdMusic" means "§dMusic", and "§6eBay" is fine
# "§leet-tracker" is a sign with its color missing, so the l is the word's own. The prompt asks for none of these codes.
# A word that starts with a color's letter cannot be told apart, except the one project name that does.
BARE = re.compile(r"§(?=[fk-o][a-z]|cut-coach)")
DASH = re.compile(r"(?<=\S)[ \t]*—[ \t]*(?=\S)|(?<=[^\s\d])[ \t]+–[ \t]+(?=\S)|(?<=\d)[ \t]+–[ \t]+(?=[^\s\d])")
CODE = re.compile(r"§([0-9a-fk-or]?)")       # a sign before any other character is a slip: the sign goes, the character stays
KEPT = set("6abcder")                        # gold, green, aqua, red, pink, yellow, reset: all readable on the panel's dirt


def tidy(text: str) -> str:
    """The model's answer without its usual slips: a code doubled or left out, markdown bold, and a dash between clauses."""
    return DASH.sub(", ", DOUBLED.sub("§", BARE.sub("", text)).replace("**", ""))


def plain(text: str) -> str:
    """The answer with every code removed."""
    return CODE.sub("", text)


def clean(text: str) -> str:
    """The answer with only the codes the widget draws. A sign with no color ends the color before it."""
    return CODE.sub(lambda m: m[0] if m[1] in KEPT else "" if m[1] else "§r", text)


def tint(text: str, profile: dict) -> str:
    """Color names and numbers in an answer the model left plain."""
    if re.search("§[6a-e]", text):
        return text
    names = {"6": [p["name"] for p in profile["projects"]], "b": [s["name"] for s in profile["skills"]],
             "d": ["Trinity Dining", "Trinity College", "UWC", "Music", "Lebanon"]}
    code = {n.lower(): c for c, ns in names.items() for n in ns}
    words = "|".join(re.escape(n) for n in sorted(code, key=len, reverse=True))
    return re.sub(rf"(?<![\w@./-])(?:{words}|\d+(?:,\d{{3}})*(?:\.\d+)?\+?)(?![\w@/-]|\.\w)",
                  lambda m: f"§{code.get(m[0].lower(), 'e')}{m[0]}§r", plain(text), flags=re.IGNORECASE)
