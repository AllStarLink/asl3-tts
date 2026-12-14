#
# Copyright 2024-2026 AllStarLink Inc., Jason McCormick N8EI
#
# Distributed under the MIT License
# https://opensource.org/license/mit
#
"""Sound prompt manifests.

A manifest lists Asterisk sound files and the words each one says, one
per line, in the same format as Asterisk's core-sounds-<lang>.txt:

    digits/1: one
    rpt/thetimeis: The time is

Lines starting with ';' or '#' are comments. Text in [brackets],
(parentheses) or <angle brackets> is a note, not speech, and is removed;
an entry with no speech left (such as "<beep ascending>", or Asterisk's
"silence/1: (1 second of silence)") is skipped and Asterisk falls back to
the stock file.

Text in [[double brackets]] is kept: piper reads it as espeak-ng (IPA)
phonemes, for words a voice says badly when they are spelled normally.

Sets are named lists of manifests, defined in the language's sets.conf:

    asl  = base.txt rpt.txt overrides.txt
    full = @core core.txt base.txt rpt.txt overrides.txt

'@core' is the installed Asterisk core sound index. Later manifests
override earlier ones, so overrides.txt fixes wording from the others.
"""

import os
import re
from collections import OrderedDict

NAME_RE = re.compile(r"^[A-Za-z0-9_][A-Za-z0-9_./-]*$")


class ManifestError(Exception):
    pass


def clean_text(text):
    """Remove notes from text but keep [[phonemes]]."""
    text = re.sub(r"(\[\[.*?\]\])|\[[^\]]*\]|\([^)]*\)|<[^>]*>",
                  lambda m: m.group(1) or " ", text)
    return " ".join(text.split())


def parse(path):
    entries = OrderedDict()
    with open(path, encoding="utf-8") as f:
        for lineno, line in enumerate(f, 1):
            line = line.strip()
            if not line or line[0] in ";#":
                continue
            if ":" not in line:
                raise ManifestError(f"{path}:{lineno}: expected 'name: text'")
            name, text = line.split(":", 1)
            name = name.strip()
            if not NAME_RE.match(name) or ".." in name.split("/"):
                raise ManifestError(f"{path}:{lineno}: bad sound name {name!r}")
            entries[name] = clean_text(text)
    return entries


def manifest_dir(share_dir, lang):
    return os.path.join(share_dir, "manifests", lang)


def read_sets(share_dir, lang):
    path = os.path.join(manifest_dir(share_dir, lang), "sets.conf")
    sets = OrderedDict()
    if not os.path.exists(path):
        return sets
    with open(path, encoding="utf-8") as f:
        for line in f:
            line = line.strip()
            if not line or line[0] in ";#" or "=" not in line:
                continue
            name, files = line.split("=", 1)
            sets[name.strip()] = files.split()
    return sets


def load(share_dir, lang, set_name=None, extra=(), core_index=None):
    """Merge a set's manifests and any extra manifest files.

    Returns an OrderedDict of sound name -> text, without silent entries.
    """
    paths = []
    if set_name and set_name != "none":
        sets = read_sets(share_dir, lang)
        if set_name not in sets:
            have = ", ".join(sets) or "none"
            raise ManifestError(f"no sound set '{set_name}' for language '{lang}' "
                                f"(available: {have}); use --manifest FILE")
        for fn in sets[set_name]:
            if fn == "@core":
                if not core_index or not os.path.exists(core_index):
                    raise ManifestError(f"Asterisk core sound index not found: {core_index}")
                paths.append(core_index)
            else:
                paths.append(os.path.join(manifest_dir(share_dir, lang), fn))
    paths.extend(extra)
    if not paths:
        raise ManifestError("nothing to build: give --set or --manifest")
    merged = OrderedDict()
    for p in paths:
        merged.update(parse(p))
    return OrderedDict((k, v) for k, v in merged.items() if v)
