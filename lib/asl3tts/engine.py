#
# Copyright 2024-2026 AllStarLink Inc., Jason McCormick N8EI
#
# Distributed under the MIT License
# https://opensource.org/license/mit
#
"""Text to speech with piper, converted to Asterisk sound formats with sox."""

import contextlib
import json
import os
import re
import subprocess
import sys
import tempfile

SOX = os.environ.get("ASL3TTS_SOX", "/usr/bin/sox")

# Asterisk sound formats we can write. Each maps to a file extension and
# the sox output options. Everything is mono; telephony formats are 8 kHz.
FORMATS = {
    "ulaw": (".ulaw", ["-r", "8000", "-c", "1", "-t", "ul"]),
    "ul": (".ul", ["-r", "8000", "-c", "1", "-t", "ul"]),
    "alaw": (".alaw", ["-r", "8000", "-c", "1", "-t", "al"]),
    "gsm": (".gsm", ["-r", "8000", "-c", "1", "-t", "gsm"]),
    "wav": (".wav", ["-r", "8000", "-c", "1", "-b", "16", "-e", "signed-integer", "-t", "wav"]),
    "sln16": (".sln16", ["-r", "16000", "-c", "1", "-b", "16", "-e", "signed-integer", "-t", "raw"]),
}

# Strip leading and trailing silence so that concatenated prompts
# ("node" "two" "seven" ...) do not have long gaps, then pad a little back.
TRIM_EFFECTS = [
    "silence", "1", "0.02", "0.5%", "reverse",
    "silence", "1", "0.02", "0.5%", "reverse",
    "pad", "0.03", "0.05",
]

# Piper voices learn from whole sentences. Given one short phrase on its
# own, they often stretch it to several seconds of noise. Short text is
# therefore said at the end of a carrier sentence ("The next word is
# one.") and cut out at the phoneme boundary, which needs a voice that
# reports phoneme timing (see alignment.py). Carriers are
# per language family; voices in other languages say the text on its own.
CARRIERS = {"en": "The next word is"}
CARRIER_MAX_WORDS = 4
# Bump when the way audio is made changes, so voice packs are rebuilt
SYNTH_VERSION = 4


class TTSError(Exception):
    pass


# Built-in voice choices and the Debian package that provides each voice,
# the default first. Both were trained on public domain LibriVox recordings
# (kristin from scratch, john starting from kristin) and are themselves
# public domain. "custom" is set in the config file.
PRESETS = {
    "female": {"voice": "en_US-kristin-medium", "speaker": None, "length_scale": None,
               "package": "asl3-tts-voice-kristin"},
    "male": {"voice": "en_US-john-medium", "speaker": None, "length_scale": None,
             "package": "asl3-tts-voice-john"},
}


def check_formats(formats):
    bad = [f for f in formats if f not in FORMATS]
    if bad:
        raise TTSError(f"unknown format(s): {', '.join(bad)}; choose from {', '.join(FORMATS)}")


def resolve_model(name, voice_dir):
    """Find the .onnx model for a voice name, a file name or a path."""
    candidates = []
    if os.path.sep in name or name.endswith(".onnx"):
        candidates.append(name)
    base = name[:-5] if name.endswith(".onnx") else name
    candidates.append(os.path.join(voice_dir, base + ".onnx"))
    for c in candidates:
        if os.path.isfile(c):
            if not os.path.isfile(c + ".json"):
                raise TTSError(f"voice config not found: {c}.json")
            return c
    raise TTSError(f"voice not found: {name} (looked in {voice_dir}); "
                   f"install it with: asl-tts-voice install {base}")


def voice_info(model_path):
    """Return the parsed .onnx.json of a voice."""
    with open(model_path + ".json", encoding="utf-8") as f:
        return json.load(f)


@contextlib.contextmanager
def _muted_stderr():
    """Mute C-level stderr while piper and onnxruntime load.

    Debian's onnxruntime prints hundreds of harmless "Schema error" lines
    when a model is loaded; keep them off the terminal unless debugging.
    """
    if os.environ.get("ASL3TTS_DEBUG"):
        yield
        return
    sys.stderr.flush()
    saved = os.dup(2)
    devnull = os.open(os.devnull, os.O_WRONLY)
    try:
        os.dup2(devnull, 2)
        yield
    finally:
        os.dup2(saved, 2)
        os.close(saved)
        os.close(devnull)


class Synth:
    """A loaded piper voice that writes Asterisk sound files."""

    def __init__(self, model_path, speaker=None, length_scale=None, noise_scale=None,
                 noise_w_scale=None, volume=1.0, sentence_silence=0.2, effects=None):
        with _muted_stderr():
            from piper_tts import PiperVoice, SynthesisConfig
            self.voice = PiperVoice.load(model_path)

        self.model_path = model_path
        self.sample_rate = self.voice.config.sample_rate
        info = voice_info(model_path)
        family = (info.get("language", {}).get("family")
                  or self.voice.config.espeak_voice.split("-")[0]).lower()
        # A model patched for alignments has a second output
        has_alignments = len(self.voice.session.get_outputs()) > 1
        self.carrier = CARRIERS.get(family) if has_alignments else None
        self._carrier_phonemes = None
        self.sentence_silence = sentence_silence or 0.0
        self.effects = list(effects or [])
        self.syn_config = SynthesisConfig(
            speaker_id=self._speaker_id(speaker),
            length_scale=length_scale,
            noise_scale=noise_scale,
            noise_w_scale=noise_w_scale,
            volume=volume if volume is not None else 1.0,
        )

    def _speaker_id(self, speaker):
        if speaker is None or speaker == "":
            return None
        id_map = voice_info(self.model_path).get("speaker_id_map") or {}
        if str(speaker).isdigit():
            sid = int(speaker)
            if id_map and sid not in id_map.values():
                raise TTSError(f"speaker id {sid} not in this voice (0-{max(id_map.values())})")
            if not id_map and sid != 0:
                raise TTSError("this voice has only one speaker")
            return sid if id_map else None
        if speaker in id_map:
            return id_map[speaker]
        raise TTSError(f"speaker '{speaker}' not in this voice; "
                       f"see: asl-tts-voice info {os.path.basename(self.model_path)}")

    def pcm(self, text):
        """Synthesize text to 16-bit mono PCM at the voice's sample rate."""
        gap = b"\x00\x00" * int(self.sample_rate * self.sentence_silence)
        out = bytearray()
        for sentence in self._sentences(text):
            for audio in self._sentence_pcm(sentence):
                if out:
                    out += gap
                out += audio
        if not out:
            raise TTSError(f"no audio produced for text: {text!r}")
        return bytes(out)

    def _sentences(self, text):
        """Split text into sentences, so that each short one gets the carrier.

        Piper says each sentence separately, so a short sentence is garbled
        even in a longer message. If piper would not split the text into the
        same number of sentences, it is left whole.
        """
        parts = re.split(r"(?<=[.!?])\s+", text.strip())
        if (self.carrier and len(parts) > 1 and any(_is_short(p) for p in parts)
                and len(self.voice.phonemize(text)) == len(parts)):
            return parts
        return [text]

    def _sentence_pcm(self, text):
        """Return a list of PCM pieces for text, using the carrier if it is short."""
        if self.carrier and _is_short(text):
            audio = self._carrier_pcm(text)
            if audio:
                return [audio]
        return [c.audio_int16_bytes for c in self.voice.synthesize(text, self.syn_config)]

    def _carrier_pcm(self, text):
        """Say text at the end of the carrier sentence and return only text.

        Returns None if the carrier cannot be used for this text, so the
        caller can fall back to saying it on its own.
        """
        if self._carrier_phonemes is None:
            self._carrier_phonemes = [p for sent in self.voice.phonemize(self.carrier)
                                      for p in sent]
        end = "?" if text.rstrip().endswith("?") else "."
        chunks = list(self.voice.synthesize(f"{self.carrier} {text.rstrip(' .!?')}{end}",
                                            self.syn_config, include_alignments=True))
        if len(chunks) != 1 or not chunks[0].phoneme_alignments:
            return None
        aligns = chunks[0].phoneme_alignments
        phonemes = [a.phoneme for a in aligns]
        # aligns[0] is the start-of-sentence marker; the carrier follows
        k = 1 + len(self._carrier_phonemes)
        if phonemes[1:k] != self._carrier_phonemes:
            return None
        while k < len(phonemes) and phonemes[k] == " ":
            k += 1
        start = sum(a.num_samples for a in aligns[:k])
        audio = chunks[0].audio_int16_array[start:]
        return audio.tobytes() if len(audio) else None

    def write(self, text, basepath, formats=("ulaw",), trim=False):
        """Write text as basepath + extension for each format.

        Files are written to a temporary name and renamed into place so
        Asterisk never sees a partial file. Returns the paths written.
        """
        return self.write_pcm(self.pcm(text), basepath, formats, trim)

    def write_pcm(self, pcm, basepath, formats=("ulaw",), trim=False):
        """Write PCM from pcm() as basepath + extension for each format."""
        check_formats(formats)
        directory = os.path.dirname(basepath) or "."
        os.makedirs(directory, exist_ok=True)
        effects = (TRIM_EFFECTS if trim else []) + self.effects
        written = []
        for fmt in formats:
            ext, opts = FORMATS[fmt]
            final = basepath + ext
            fd, tmp = tempfile.mkstemp(prefix=".asl3tts-", suffix=ext, dir=directory)
            os.close(fd)
            cmd = [SOX, "-q", "-t", "raw", "-r", str(self.sample_rate), "-e", "signed-integer",
                   "-b", "16", "-c", "1", "-", *opts, tmp, *effects]
            try:
                res = subprocess.run(cmd, input=pcm, capture_output=True)
                if res.returncode != 0:
                    raise TTSError(f"sox failed for {final}: {res.stderr.decode(errors='replace').strip()}")
                os.chmod(tmp, 0o644)
                os.replace(tmp, final)
            finally:
                if os.path.exists(tmp):
                    os.unlink(tmp)
            written.append(final)
        return written


def _is_short(text):
    """True for one short sentence: up to CARRIER_MAX_WORDS words."""
    words = text.split()
    return 0 < len(words) <= CARRIER_MAX_WORDS and not re.search(r"[.!?]\s+\S", text)


def default_voice(cfg):
    """The default voice: the config's, or else the first installed preset."""
    name = cfg.get("voice", "default")
    if name:
        return name
    for preset, p in PRESETS.items():
        try:
            resolve_model(p["voice"], cfg.get("voice", "voice_dir"))
            return preset
        except TTSError:
            continue
    return next(iter(PRESETS))


def resolve_voice(cfg, voice=None, speaker=None, length_scale=None):
    """Work out which model, speaker and speed to use.

    voice is a preset (female, male, custom), a voice name or a model
    path; None means default_voice(). Presets carry their own speaker
    and speed; a plain voice name uses the voice's own. An explicit speaker
    or length_scale overrides either. Returns a dict with preset, voice,
    model, speaker and length_scale.
    """
    name = voice or default_voice(cfg)
    if name in PRESETS:
        preset = dict(PRESETS[name])
    elif name == "custom":
        preset = {"voice": cfg.get("voice", "custom_voice"),
                  "speaker": cfg.get("voice", "speaker") or None,
                  "length_scale": cfg.getfloat("voice", "length_scale")}
        if not preset["voice"]:
            raise TTSError("the custom voice needs custom_voice set in the config file")
    else:
        preset = {"voice": name, "speaker": None, "length_scale": None}
        name = None
    try:
        model = resolve_model(preset["voice"], cfg.get("voice", "voice_dir"))
    except TTSError:
        if not preset.get("package"):
            raise
        raise TTSError(f"the {name} voice ({preset['voice']}) is not installed; "
                       f"install it with: apt install {preset['package']}") from None
    return {
        "preset": name,
        "voice": os.path.basename(model)[: -len(".onnx")],
        "model": model,
        "speaker": speaker if speaker not in (None, "") else preset["speaker"],
        "length_scale": length_scale if length_scale is not None else preset["length_scale"],
    }


def describe_voice(rv):
    """One line naming a resolved voice, e.g. 'female (en_US-kristin-medium)'."""
    extra = [f"speaker {rv['speaker']}"] if rv["speaker"] not in (None, "") else []
    if rv["length_scale"] is not None:
        extra.append(f"speed {rv['length_scale']}")
    inner = ", ".join([rv["voice"]] + extra)
    return f"{rv['preset']} ({inner})" if rv["preset"] else (
        f"{rv['voice']} ({', '.join(extra)})" if extra else rv["voice"])


def synth_from_config(cfg, rv, effects_key=None):
    """Build a Synth for a resolve_voice() result, with the config's other settings."""
    effects = cfg.get(effects_key[0], effects_key[1]).split() if effects_key else []
    return Synth(
        rv["model"],
        speaker=rv["speaker"],
        length_scale=rv["length_scale"],
        noise_scale=cfg.getfloat("voice", "noise_scale"),
        noise_w_scale=cfg.getfloat("voice", "noise_w_scale"),
        volume=cfg.getfloat("voice", "volume"),
        sentence_silence=cfg.getfloat("voice", "sentence_silence"),
        effects=effects,
    )
