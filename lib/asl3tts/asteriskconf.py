#
# Copyright 2024-2026 AllStarLink Inc., Jason McCormick N8EI
#
# Distributed under the MIT License
# https://opensource.org/license/mit
#
"""Read and change defaultlanguage in asterisk.conf.

Only the one line is changed; comments, order, owner and permissions are
kept, and the previous file is saved beside it as BACKUP_SUFFIX.
"""

import os
import re
import shutil
import subprocess
import tempfile

ASTERISK = os.environ.get("ASL3TTS_ASTERISK", "/usr/sbin/asterisk")
BACKUP_SUFFIX = ".asl3-tts.bak"
SECTION_RE = re.compile(r"^\s*\[([^\]]+)\]")
SETTING_RE = re.compile(r"^([ \t]*defaultlanguage[ \t]*=>?[ \t]*)([^;\r\n]*?)([ \t]*(?:;.*)?[\r\n]*)$", re.I)
SAMPLE_RE = re.compile(r"^\s*;\s*defaultlanguage\s*=", re.I)


def _read(path):
    # surrogateescape and newline="" keep every other byte as it was
    with open(path, encoding="utf-8", errors="surrogateescape", newline="") as f:
        return f.read().splitlines(keepends=True)


def _scan(lines):
    """Find line numbers: (last setting, commented sample, [options] header)."""
    setting = sample = header = None
    in_options = in_comment = False
    for i, line in enumerate(lines):
        # ;-- starts a block comment (but ;--- does not) and --; ends it
        if in_comment:
            in_comment = "--;" not in line
            continue
        if re.match(r"^\s*;--(?!-)", line):
            in_comment = "--;" not in line.split(";--", 1)[1]
            continue
        m = SECTION_RE.match(line)
        if m:
            in_options = m.group(1).strip().lower() == "options"
            if in_options and header is None:
                header = i
        elif in_options and SETTING_RE.match(line):
            setting = i  # Asterisk uses the last one
        elif in_options and SAMPLE_RE.match(line):
            sample = i
    return setting, sample, header


def get_default_language(path):
    """The defaultlanguage set in asterisk.conf, or None if it is not set."""
    lines = _read(path)
    setting = _scan(lines)[0]
    return SETTING_RE.match(lines[setting]).group(2) or None if setting is not None else None


def set_default_language(path, lang):
    """Set defaultlanguage in asterisk.conf; returns the backup's path."""
    path = os.path.realpath(path)
    lines = _read(path)
    setting, sample, header = _scan(lines)
    eol = "\r\n" if lines and lines[0].endswith("\r\n") else "\n"
    new = f"defaultlanguage = {lang}{eol}"
    if setting is not None:
        m = SETTING_RE.match(lines[setting])
        lines[setting] = m.group(1) + lang + m.group(3)
    else:
        if lines and not lines[-1].endswith("\n"):
            lines[-1] += eol
        if header is not None:
            lines.insert((sample if sample is not None else header) + 1, new)
        else:
            lines += [eol, f"[options]{eol}", new]

    st = os.stat(path)
    backup = path + BACKUP_SUFFIX
    _replace(backup, st, lambda tmp: shutil.copyfile(path, tmp))
    _replace(path, st, lambda tmp: _write(tmp, lines))
    return backup


def _write(path, lines):
    with open(path, "w", encoding="utf-8", errors="surrogateescape", newline="") as f:
        f.writelines(lines)


def _replace(path, st, fill):
    """Write path through a temporary file with the owner and mode in st."""
    fd, tmp = tempfile.mkstemp(prefix=".asl3tts-", dir=os.path.dirname(path))
    os.close(fd)
    try:
        fill(tmp)
        os.chown(tmp, st.st_uid, st.st_gid)
        os.chmod(tmp, st.st_mode & 0o7777)
        os.replace(tmp, path)
    finally:
        if os.path.exists(tmp):
            os.unlink(tmp)


def running_default_language():
    """The default language Asterisk is running with, or None if unknown."""
    try:
        res = subprocess.run([ASTERISK, "-rx", "core show settings"],
                             capture_output=True, text=True, timeout=10)
    except (OSError, subprocess.TimeoutExpired):
        return None
    m = re.search(r"^\s*Default language:\s*(\S+)", res.stdout, re.M)
    return m.group(1) if m else None
