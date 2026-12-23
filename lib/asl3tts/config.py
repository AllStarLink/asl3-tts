#
# Copyright 2024-2026 AllStarLink Inc., Jason McCormick N8EI
#
# Distributed under the MIT License
# https://opensource.org/license/mit
#
"""Configuration for the asl3-tts tools.

Settings come from /etc/asl3-tts/asl3-tts.conf (INI format). Every key
is optional; the defaults below apply when a key or the file is missing.
The ASL3TTS_CONF environment variable points at a different file.
"""

import configparser
import os

CONF_FILE = os.environ.get("ASL3TTS_CONF", "/etc/asl3-tts/asl3-tts.conf")
SHARE_DIR = os.environ.get("ASL3TTS_SHARE", "/usr/share/asl3-tts")

DEFAULTS = {
    "voice": {
        "voice_dir": "/var/lib/piper-tts",
        "default": "male",
        "custom_voice": "en_US-norman-medium",
        "speaker": "",
        "length_scale": "",
        "noise_scale": "",
        "noise_w_scale": "",
        "sentence_silence": "0.2",
        "volume": "1.0",
        "catalog_url": "https://huggingface.co/rhasspy/piper-voices/resolve/main/voices.json",
        "download_base": "https://huggingface.co/rhasspy/piper-voices/resolve/main",
        "cache_dir": "/var/cache/asl3-tts",
    },
    "speak": {
        "playtype": "localplay",
        "tmp_dir": "/tmp",
    },
    "soundpack": {
        "sounds_dir": "/usr/share/asterisk/sounds",
        "asterisk_conf": "/etc/asterisk/asterisk.conf",
        "core_index": "/usr/share/asterisk/sounds/en/core-sounds-en.txt",
        "formats": "ulaw",
        "set": "full",
        "trim": "yes",
        "effects": "",
    },
    "nodenames": {
        "output_dir": "/var/lib/asterisk/sounds/custom/nodenames",
        "template": "{callsign}",
        "style": "letters",
        "formats": "ulaw",
        "nodedb_url": "https://allmondb.allstarlink.org/",
        "rpt_conf": "/etc/asterisk/rpt.conf",
        "trim": "yes",
        "effects": "",
    },
}


class Config:
    """Thin wrapper around ConfigParser with the package defaults."""

    def __init__(self, path=CONF_FILE):
        self.path = path
        self.cp = configparser.ConfigParser(interpolation=None, inline_comment_prefixes=(";", "#"))
        self.cp.read_dict(DEFAULTS)
        if path and os.path.exists(path):
            self.cp.read(path)

    def get(self, section, key):
        return self.cp.get(section, key, fallback="").strip()

    def getfloat(self, section, key):
        val = self.get(section, key)
        return float(val) if val else None

    def getint(self, section, key):
        val = self.get(section, key)
        return int(val) if val else None

    def getbool(self, section, key):
        return self.get(section, key).lower() in ("1", "yes", "true", "on")

    def getlist(self, section, key):
        return [v.strip() for v in self.get(section, key).split(",") if v.strip()]
