% asl-tts-soundpack(1) ASL3 2026
% Jason McCormick
% December 2026

# NAME

asl-tts-soundpack - build an Asterisk voice pack from a piper voice

# SYNOPSIS

`asl-tts-soundpack build [ -v VOICE ] [ -L LANG ] [ -S SET ] [ -m MANIFEST ]... [ options ]`

`asl-tts-soundpack list`

`asl-tts-soundpack default [ LANG ]`

`asl-tts-soundpack remove LANG...`

`asl-tts-soundpack sets [ LANG ]`

# DESCRIPTION

asl-tts-soundpack speaks every prompt Asterisk and app\_rpt use (numbers,
letters, the phonetic alphabet, times, dates, app\_rpt telemetry such as
"connected", "the time is" and "node", and Asterisk's own voicemail,
conference and other prompts) in a piper voice, and saves them as a new
Asterisk sound language. Set that language as Asterisk's default
and the node's telemetry speaks in the new voice.

The pack is written to /usr/share/asterisk/sounds/LANG. LANG defaults to
the voice's language and choice, e.g. en\_female or en\_male; for any
other voice it is the language and voice name, e.g. en\_john for
en\_US-john-medium, with the speaker added if one is given.

The name is only a label; "female" has no special meaning to Asterisk. When
a sound is not found in the channel's language, Asterisk removes the part
after the last "\_" and tries again, so with en\_female it looks in en\_female
and then en. Prompts not in the pack are therefore played in the stock
voice. The Asterisk documentation linked in **SEE ALSO** explains this
search.

To use the pack for all telemetry, make it Asterisk's default language and
restart Asterisk, which drops any connections:

```
asl-tts-soundpack default en_female
systemctl restart asterisk
```

**default** sets defaultlanguage in the [options] section of
/etc/asterisk/asterisk.conf. It changes only that line and saves the old
file as asterisk.conf.asl3-tts.bak. It does not restart Asterisk. Without
LANG, it shows the language set in the file and the one the running
Asterisk uses. "asl-tts-soundpack default en" goes back to the stock
sounds.

To use it only for some callers, set language=en\_female on their channel
(for example in iax.conf) instead.

Running build again only makes prompts that are missing or whose wording
or voice settings changed, so an interrupted build can be resumed, and
editing a manifest rebuilds only what changed. Use **--force** to rebuild
everything.

asl-tts-soundpack never writes into a directory it did not create, so the
stock "en" sounds cannot be overwritten. **remove** deletes only packs it
made, and not the one set as Asterisk's default language.

# SOUND SETS AND MANIFESTS

A manifest lists sound files and their words, one per line, in the same
format as Asterisk's core-sounds-en.txt:

```
digits/1: one
rpt/thetimeis: the time is
```

Lines starting with ";" or "#" are comments. Text in [brackets],
(parentheses) or \<angle brackets\> is a note, not speech, and is
removed; entries with no words left, such as Asterisk's silence files and
beeps, are skipped so the stock file is played.

If a voice says a word badly, give its sounds as espeak-ng phonemes in
double brackets. A leading comma adds a short pause before the word:

```
phonetic/r_p: [[ɹˈəʊmiːˌəʊ]]
phonetic/d_p: [[, dˈɛltʌ]]
```

The package's English manifests are in /usr/share/asl3-tts/manifests/en.
"asl-tts-soundpack sets" lists the named sets:

* **full** (default): every spoken Asterisk core prompt (voicemail, IVR,
  conference), from Asterisk's core-sounds-en.txt, plus everything in
  asl (about 620 prompts; about 9 minutes on a Raspberry Pi 4). Beeps
  and tones are not speech and keep their stock sounds.
* **asl**: numbers, letters, phonetics, time and date words, and
  app\_rpt telemetry (about 230 prompts; about 2 minutes on a Pi 4)
* **rpt**: only the app\_rpt telemetry words
* **none**: only the manifests given with -m

Use **-m FILE** to add your own prompts or change the wording of any
prompt; later entries replace earlier ones. For a language with no
packaged manifests, give **-S none -m FILE** with your translations.

# OPTIONS

* **-v VOICE**: female, male, custom, or an installed voice name (default
  from the config file, or female if it is installed, otherwise male)
* **-L LANG**: Asterisk language name for the pack
* **-S SET**: sound set: full, asl, rpt or none (default from the config
  file: full)
* **-m FILE**: extra manifest; may be given more than once
* **--manifest-lang LANG**: which language's manifests and sets to use
  (default: the voice's language, e.g. en)
* **-s SPEAKER**: speaker id or name for multi-speaker voices
* **-l SPEED**: length scale; below 1.0 is faster
* **-F FORMATS**: comma list of formats: ulaw (default), gsm, wav, sln16,
  alaw
* **-d DIR**: Asterisk sounds directory (default /usr/share/asterisk/sounds)
* **--only GLOB**: build only prompts matching GLOB, e.g. 'rpt/\*'
* **--no-trim**: keep the silence piper puts before and after speech
* **--force**: rebuild every prompt
* **-n**, **--dry-run**: show what would be built

# FILES

/etc/asl3-tts/asl3-tts.conf
: Defaults in [soundpack]; extra sox effects for every prompt can be set
  with effects=

/usr/share/asl3-tts/manifests/
: Packaged manifests and sets.conf for each language

/etc/asterisk/asterisk.conf
: Read and changed by **default**

LANG/.asl3-tts-soundpack.json
: Record of how the pack was built

# EXAMPLE

```
asl-tts-voice install en_US-lessac-medium
asl-tts-soundpack build -v en_US-lessac-medium -L en_lessac
asl-tts-soundpack build -v en_US-lessac-medium -L en_lessac -m my-prompts.txt
asl-tts-soundpack list
```

# SEE ALSO

asl-tts(1), asl-tts-voice(1), asl-tts-nodenames(1)

Sound Prompt Searching based on Channel Language:
<https://docs.asterisk.org/Deployment/Internationalization-and-Localization/Sound-Prompt-Searching-based-on-Channel-Language>

# COPYRIGHT

Copyright (C) 2026 Jason McCormick and AllStarLink
under the terms of the MIT License.
