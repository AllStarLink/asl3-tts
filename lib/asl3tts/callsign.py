#
# Copyright 2024-2026 AllStarLink Inc., Jason McCormick N8EI
#
# Distributed under the MIT License
# https://opensource.org/license/mit
#
"""Turn node numbers and callsigns into text a TTS voice says clearly."""

import re

PHONETIC = {
    "A": "Alpha", "B": "Bravo", "C": "Charlie", "D": "Delta", "E": "Echo",
    "F": "Foxtrot", "G": "Golf", "H": "Hotel", "I": "India", "J": "Juliett",
    "K": "Kilo", "L": "Lima", "M": "Mike", "N": "November", "O": "Oscar",
    "P": "Papa", "Q": "Quebec", "R": "Romeo", "S": "Sierra", "T": "Tango",
    "U": "Uniform", "V": "Victor", "W": "Whiskey", "X": "X-ray",
    "Y": "Yankee", "Z": "Zulu",
}

DIGITS = {
    "0": "zero", "1": "one", "2": "two", "3": "three", "4": "four",
    "5": "five", "6": "six", "7": "seven", "8": "eight", "9": "nine",
}

SYMBOLS = {"/": "stroke", "-": "dash", ".": "dot"}

STYLES = ("letters", "phonetic")


def spell(text, style="letters"):
    """Spell a callsign one character at a time.

    Characters are separated by commas: run together, "N8EI" is read as
    "N eight I" by espeak, while "N, 8, E, I" is read letter by letter.
    """
    if style not in STYLES:
        raise ValueError(f"unknown style {style!r}; use one of {', '.join(STYLES)}")
    words = []
    for ch in text.strip().upper():
        if ch.isspace():
            continue
        if ch.isdigit():
            words.append(DIGITS[ch])
        elif ch in SYMBOLS:
            words.append(SYMBOLS[ch])
        elif style == "phonetic" and ch in PHONETIC:
            words.append(PHONETIC[ch])
        elif ch.isalnum():
            words.append(ch)
    return ", ".join(words)


def digits(number):
    """Say a node number digit by digit, as app_rpt does."""
    return ", ".join(DIGITS.get(c, c) for c in str(number) if c.isalnum())


CALLSIGN_RE = re.compile(r"^[A-Za-z0-9/-]{3,12}$")


def looks_like_callsign(text):
    return bool(CALLSIGN_RE.match(text or "")) and any(c.isdigit() for c in text) \
        and any(c.isalpha() for c in text)


def render(template, node, callsign="", description="", location="", style="letters"):
    """Fill a nodename template.

    Fields: {node} digit by digit, {node_raw}, {callsign} spelled out,
    {callsign_raw}, {description}, {location}.
    """
    spoken = spell(callsign, style) if looks_like_callsign(callsign) else (callsign or "")
    text = template.format(
        node=digits(node), node_raw=node,
        callsign=spoken, callsign_raw=callsign or "",
        description=description or "", location=location or "",
    )
    text = re.sub(r"\s*,(\s*,)+", ",", text)
    text = " ".join(text.split()).strip(" ,")
    # Nothing speakable (e.g. a callsign of "_"): no file, app_rpt says the digits
    return text if any(c.isalnum() for c in text) else ""
