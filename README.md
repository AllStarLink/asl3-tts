# ASL3 Text to Speech

Text to speech for AllStarLink 3 nodes, using the
[piper](https://github.com/OHF-Voice/piper1-gpl) neural TTS engine. Piper
runs on the node itself, with no cloud service, and has free voices in
dozens of languages; browse them on [piperhub.org](https://piperhub.org/)
or in the [piper voice catalog](https://huggingface.co/rhasspy/piper-voices).

Requires Debian 12 (bookworm) or Debian 13 (trixie), on amd64 or arm64.

## Tools

| Command | What it does |
| --- | --- |
| `asl-tts` | Speak text on a node now, or save it as a sound file |
| `asl-tts-voice` | List, install (catalog, piperhub.org, URL, file), inspect and remove voices |
| `asl-tts-soundpack` | Build a whole Asterisk voice pack (every spoken Asterisk and app_rpt prompt) in a piper voice |
| `asl-tts-nodenames` | Make app_rpt nodename files so nodes are announced by callsign |

Each has a man page. Settings are in `/etc/asl3-tts/asl3-tts.conf`.

## Voices

Installing `asl3-tts` also installs one voice, `en_US-kristin-medium`, a US
English female voice. The tools offer three choices with `-v`, set by `default =` in the
config file:

| Choice | What it uses |
| --- | --- |
| `female` (default) | `en_US-kristin-medium`, in the `asl3-tts-voice-kristin` package (installed by default) |
| `male` | `en_US-john-medium`, in the `asl3-tts-voice-john` package (`apt install asl3-tts-voice-john`) |
| `custom` | the `custom_voice`, `speaker` and `length_scale` set in the config file |

Both were trained on public domain LibriVox recordings (Kristin from
scratch, and John starting from Kristin) and are public domain themselves.

Any installed voice can also be used by name.

`asl3-tts` needs one voice package, but not a particular one: each voice
package provides the virtual package `asl3-tts-voice`. To use only the
male voice, install `asl3-tts-voice-john` and then remove
`asl3-tts-voice-kristin`; the tools then use the male voice by default.
Installing `asl3-tts` and `asl3-tts-voice-john` in one command also gives
only the male voice; add `asl3-tts-voice-kristin` to get both.

Before 3.0-5 the default was a male voice, `en_US-norman-medium`, which often
garbled short sentences. Upgrading replaces it with the female voice; for
a male voice, install `asl3-tts-voice-john`. A voice pack made with Norman
(`en_male`) keeps his recordings until it is rebuilt or another pack is set
as the default.

## Quick start

```bash
# Speak on node 1999 (female voice), then in the male voice
asl-tts -n 1999 -t "Good morning"
apt install asl3-tts-voice-john
asl-tts -n 1999 -v male -t "Good morning"

# Make the node's telemetry speak in the female voice
asl-tts-soundpack build -v female
asl-tts-soundpack default en_female
systemctl restart asterisk

# Find and install another voice
asl-tts-voice list --remote --lang en
asl-tts-voice install en_US-libritts_r-medium
asl-tts-voice install https://piperhub.org/model/siwis-french-fr-medium/

# Announce your nodes and some friends by callsign
asl-tts-nodenames --local -n 2000 -n 27339
#   then set nodenames = /var/lib/asterisk/sounds/custom/nodenames in rpt.conf
```

## How it is built

The package installs the piper-tts and onnxruntime wheels from PyPI
(versions pinned and checksummed in `piper/Makefile`) into
`/usr/lib/asl3-tts/python`, and uses Debian's `python3-numpy`. Debian's
`python3-onnxruntime` is not used because it crashes on the Raspberry Pi 4.
The piper wheel includes espeak-ng and its data. Rather than keep the voice models in git,
`voices/Makefile` downloads them from a pinned revision of the piper voice
repository and checks their checksums. `make fetch` downloads everything;
`make deb` does that before making the source tarball, so the package
build itself needs no network. At install time each voice model gets an
extra output that reports phoneme timing (`lib/asl3tts/alignment.py`,
which needs `python3-onnx`). Piper voices garble a single word said on
its own, so each short sentence (up to four words) is said at the end of a
carrier sentence, "The next word is ...", and cut out using that timing.
The same step replaces the model's random noise with a fixed table, so a
voice says the same text the same way every time and every node builds
the same prompts. Only the amd64 build makes the
voice packages (architecture `all`). The Make and Publish Pkgs workflow
builds everything and publishes it together; if you publish by hand,
publish amd64 before arm64 for the same Debian release.

Asterisk prompt wording for voice packs is in
`share/manifests/<lang>/`, in the same `name: text` format as Asterisk's
`core-sounds-en.txt`. Manifests for other languages are welcome.

## Bugs

Report bugs to https://github.com/AllStarLink/asl3-tts/issues

## Copyright

Copyright (C) 2024-2026 Jason McCormick and AllStarLink under the terms
of the MIT License. piper-tts is GPL-3.0-or-later. The packaged voices are
public domain; see `debian/copyright`.
